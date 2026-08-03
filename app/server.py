from __future__ import annotations

import os
import re
import logging
from pathlib import Path
from typing import Any

import psycopg
import logfire
import yaml
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from psycopg.rows import dict_row


SEMANTIC_DIR = Path(os.getenv("SEMANTIC_DIR", "/app/sematic"))
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@postgres:5432/semantic_search",
)
MAX_ROWS = int(os.getenv("MCP_MAX_ROWS", "500"))
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT_INTERNAL", "8000"))
logger = logging.getLogger(__name__)

logfire.configure(
    send_to_logfire="if-token-present",
    service_name=os.getenv("LOGFIRE_SERVICE_NAME", "retail-plm-mcp"),
    advanced=logfire.AdvancedOptions(
        base_url=os.getenv("LOGFIRE_BASE_URL", "https://logfire-us.pydantic.dev")
    ),
)
logfire.instrument_psycopg()


def load_models() -> dict[str, dict[str, Any]]:
    models: dict[str, dict[str, Any]] = {}
    for path in sorted(SEMANTIC_DIR.glob("*.yml")):
        model = yaml.safe_load(path.read_text()) or {}
        models[str(model["entity_name"]).lower()] = model
    return models


MODELS = load_models()
mcp = FastMCP(
    "Retail PLM Semantic Layer",
    host=MCP_HOST,
    port=MCP_PORT,
    transport_security=TransportSecuritySettings(
        allowed_hosts=[
            "mcp-engine",
            "mcp-engine:8000",
            "localhost",
            "localhost:*",
            "127.0.0.1",
            "127.0.0.1:*",
        ]
    ),
)


def model_for(entity: str) -> dict[str, Any]:
    model = MODELS.get(entity.lower())
    if model is None:
        available = ", ".join(sorted(m["entity_name"] for m in MODELS.values()))
        raise ValueError(f"Unknown entity '{entity}'. Available entities: {available}")
    return model


def field_names(model: dict[str, Any]) -> set[str]:
    names = {str(model["primary_key"])}
    names.update(str(item["column"]) for item in model.get("dimensions", []))
    names.update(str(item["column"]) for item in model.get("measures", []) if "column" in item)
    return names


def connect() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def sql_literal(value: Any) -> str:
    """Render a parameter value for display only; never use this for execution."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def display_sql(sql: str, parameters: list[Any]) -> str:
    """Return readable SQL with psycopg placeholders rendered for the UI."""
    parts = sql.split("%s")
    if len(parts) == 1:
        return sql
    if len(parts) - 1 != len(parameters):
        return sql
    return "".join(part + (sql_literal(parameters[index]) if index < len(parameters) else "")
                   for index, part in enumerate(parts[:-1])) + parts[-1]


@mcp.tool()
def discover_entities() -> list[dict[str, Any]]:
    """Discover all entities in the semantic layer."""
    return [
        {
            "entity_name": model["entity_name"],
            "description": model["description"],
            "physical_table": model["physical_table"],
        }
        for model in sorted(MODELS.values(), key=lambda value: value["entity_name"])
    ]


@mcp.tool()
def describe_entity(entity: str) -> dict[str, Any]:
    """Describe an entity and its business glossary."""
    model = model_for(entity)
    return {
        "entity_name": model["entity_name"],
        "description": model["description"],
        "physical_table": model["physical_table"],
        "primary_key": model["primary_key"],
        "aliases": model.get("aliases", []),
        "business_glossary": model.get("business_glossary", {}),
    }


@mcp.tool()
def list_fields(entity: str) -> dict[str, Any]:
    """List dimensions and measures defined for an entity."""
    model = model_for(entity)
    return {
        "entity_name": model["entity_name"],
        "primary_key": model["primary_key"],
        "dimensions": model.get("dimensions", []),
        "measures": model.get("measures", []),
    }


@mcp.tool()
def discover_relationships(entity: str | None = None) -> list[dict[str, Any]]:
    """Discover relationships for one entity or all entities."""
    models = [model_for(entity)] if entity else sorted(MODELS.values(), key=lambda value: value["entity_name"])
    return [
        {"entity_name": model["entity_name"], **relationship}
        for model in models
        for relationship in model.get("relationships", [])
    ]


def quote_identifier(identifier: str) -> str:
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", identifier):
        raise ValueError(f"Unsafe SQL identifier: {identifier}")
    return f'"{identifier}"'


@mcp.tool()
def generate_sql(
    entity: str,
    fields: list[str] | None = None,
    filters: dict[str, Any] | None = None,
    limit: int = 100,
    order_by: str | None = None,
) -> dict[str, Any]:
    """Generate parameterized read-only SQL from an entity and filters."""
    model = model_for(entity)
    allowed = field_names(model)

    # 1. Handle fields selection (explicit check for None vs empty list)
    selected = sorted(allowed) if fields is None else fields
    invalid = sorted(set(selected) - allowed)
    if invalid:
        raise ValueError(f"Unknown fields for {model['entity_name']}: {', '.join(invalid)}")

    # 2. Validate filters
    if filters and set(filters) - allowed:
        invalid_filters = sorted(set(filters) - allowed)
        raise ValueError(f"Unknown filter fields: {', '.join(invalid_filters)}")

    # 3. Build SELECT and FROM clauses
    sql = f"SELECT {', '.join(quote_identifier(col) for col in selected)} FROM {quote_identifier(model['physical_table'])}"
    params: list[Any] = []

    # 4. Build WHERE clause with NULL handling
    if filters:
        where_clauses = []
        for col, val in filters.items():
            quoted_col = quote_identifier(col)
            if val is None:
                where_clauses.append(f"{quoted_col} IS NULL")
            else:
                where_clauses.append(f"{quoted_col} = %s")
                params.append(val)
        sql += " WHERE " + " AND ".join(where_clauses)

    # 5. Build ORDER BY clause
    if order_by:
        descending = order_by.startswith("-")
        order_column = order_by[1:] if descending else order_by
        if order_column not in allowed:
            raise ValueError(f"Unknown order field: {order_column}")
        sql += f" ORDER BY {quote_identifier(order_column)} {'DESC' if descending else 'ASC'}"

    # 6. Apply safe limit
    try:
        parsed_limit = int(limit)
    except (ValueError, TypeError):
        parsed_limit = 100
        
    safe_limit = max(1, min(parsed_limit, MAX_ROWS))
    sql += f" LIMIT {safe_limit}"

    return {"sql": sql, "parameters": params, "entity": model["entity_name"]}

@mcp.tool()
def execute_sql(sql: str, parameters: list[Any] | None = None) -> dict[str, Any]:
    """Execute a read-only SELECT, WITH, or EXPLAIN statement."""
    if "`" in sql:
        # Some OpenAI-compatible models emit MySQL-style identifier quoting.
        # Convert only simple identifiers; never reinterpret arbitrary content.
        sql = re.sub(r"`([a-zA-Z_][a-zA-Z0-9_]*)`", r'"\1"', sql)
        if "`" in sql:
            raise ValueError(
                "PostgreSQL does not support arbitrary backtick syntax; use double quotes or plain identifiers"
            )
    logger.info("Executing SQL: %s", sql)
    logfire.info("Executing SQL: {sql}", sql=sql)
    normalized = sql.strip().lower()
    if not re.match(r"^(select|with|explain)\b", normalized):
        raise ValueError("execute_sql only permits read-only SELECT, WITH, or EXPLAIN statements")
    if ";" in sql.rstrip().rstrip(";"):
        raise ValueError("Only one SQL statement is allowed")
    if "%s" in sql and not parameters:
        raise ValueError("SQL contains %s placeholders but no parameters were supplied")
    with connect() as connection:
        connection.execute("SET TRANSACTION READ ONLY")
        connection.execute("SET LOCAL statement_timeout = '10s'")
        with connection.cursor() as cursor:
            cursor.execute(sql, parameters or [])
            rows = cursor.fetchmany(MAX_ROWS)
            columns = [description.name for description in cursor.description] if cursor.description else []
    rendered_sql = display_sql(sql, parameters or [])
    result = {
        "sql": rendered_sql,
        "parameterized_sql": sql,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
    }
    logfire.info(
        "Final SQL result: {result}",
        result=result,
    )
    return result


if __name__ == "__main__":
    mcp.run(transport=os.getenv("MCP_TRANSPORT", "streamable-http"))
