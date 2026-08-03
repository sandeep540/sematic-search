from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext, UsageLimits
from pydantic_ai.models.google import GoogleModel, GoogleModelSettings
from pydantic_ai.models.openai import OpenAIChatModel, OpenAIChatModelSettings
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.providers.openai import OpenAIProvider

from .config import Settings
from .mcp_client import MCPClient


class Text2SQLResponse(BaseModel):
    question: str
    sql: str = ""
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    row_count: int = 0
    explanation: str = ""
    error: str | None = None
    elapsed_ms: float | None = None


SYSTEM_PROMPT = """
You are a Retail PLM Text2SQL assistant.

You must use the semantic-layer MCP tools for every question. Start by discovering
entities and inspecting the relevant entity fields and relationships. Never invent
table names, columns, joins, or business meanings. Use generate_sql to create a
parameterized read-only PostgreSQL query, then use execute_sql to run it. Use
PostgreSQL identifiers, never MySQL backticks. Only SELECT, WITH, and EXPLAIN
statements are allowed. When generate_sql returns parameters, pass the exact
same parameters to execute_sql. Never mutate the database.

Use each discovery tool only as needed and at most once per entity. After the
semantic metadata is known, call generate_sql, then execute_sql, and return the
final response. Do not repeat list_fields for the same entity.

Return a concise explanation of the result. Populate the final response with the
user's question, the exact SQL executed, columns, rows, row_count, and explanation.
If the request cannot be answered from the semantic layer, return an error instead
of guessing.
""".strip()


async def run_text2sql(question: str, settings: Settings) -> Text2SQLResponse:
    settings.validate_llm()
    if settings.llm_provider == "gemini":
        provider = GoogleProvider(api_key=settings.gemini_api_key)
        model = GoogleModel(settings.gemini_model, provider=provider)
        model_settings: GoogleModelSettings = {
            "max_tokens": settings.openai_max_tokens,
            "temperature": settings.openai_temperature,
            "top_p": settings.openai_top_p,
        }
    else:
        provider = OpenAIProvider(
            base_url=settings.openai_provider_base_url,
            api_key=settings.openai_api_key,
        )
        model = OpenAIChatModel(settings.openai_model, provider=provider)
        model_settings: OpenAIChatModelSettings = {
            "max_tokens": settings.openai_max_tokens,
            "temperature": settings.openai_temperature,
            "top_p": settings.openai_top_p,
            # NVIDIA-specific OpenAI-compatible request field.
            "extra_body": {"reasoning_budget": settings.nvidia_reasoning_budget},
        }
    last_sql = ""
    last_parameters: list[Any] = []
    last_execution: dict[str, Any] = {}
    fields_cache: dict[str, dict[str, Any]] = {}

    async with MCPClient(settings.mcp_server_url, settings.mcp_max_rows) as mcp_client:
        agent = Agent(
            model=model,
            model_settings=model_settings,
            output_type=Text2SQLResponse,
            system_prompt=SYSTEM_PROMPT,
        )

        @agent.tool
        async def discover_entities(ctx: RunContext[None]) -> list[dict[str, Any]]:
            """Discover semantic entities available for querying."""
            return await mcp_client.call("discover_entities")

        @agent.tool
        async def describe_entity(ctx: RunContext[None], entity: str) -> dict[str, Any]:
            """Describe an entity and its glossary."""
            return await mcp_client.call("describe_entity", {"entity": entity})

        @agent.tool
        async def list_fields(ctx: RunContext[None], entity: str) -> dict[str, Any]:
            """List dimensions and measures for an entity."""
            cache_key = entity.lower()
            if cache_key not in fields_cache:
                fields_cache[cache_key] = await mcp_client.call("list_fields", {"entity": entity})
            return fields_cache[cache_key]

        @agent.tool
        async def discover_relationships(ctx: RunContext[None], entity: str | None = None) -> list[dict[str, Any]]:
            """Discover relationships for an entity or the full model."""
            return await mcp_client.call("discover_relationships", {"entity": entity})

        @agent.tool
        async def generate_sql(
            ctx: RunContext[None],
            entity: str,
            fields: list[str] | None = None,
            filters: dict[str, Any] | None = None,
            limit: int = 100,
            order_by: str | None = None,
        ) -> dict[str, Any]:
            """Generate safe parameterized SQL from the semantic model."""
            nonlocal last_sql, last_parameters
            result = await mcp_client.call(
                "generate_sql",
                {
                    "entity": entity,
                    "fields": fields,
                    "filters": filters,
                    "limit": limit,
                    "order_by": order_by,
                },
            )
            if isinstance(result, dict):
                last_sql = str(result.get("sql", ""))
                last_parameters = list(result.get("parameters", []))
            return result

        @agent.tool
        async def execute_sql(
            ctx: RunContext[None], sql: str, parameters: list[Any] | None = None
        ) -> dict[str, Any]:
            """Execute one read-only SQL statement."""
            nonlocal last_sql, last_parameters, last_execution
            generated_sql = last_sql
            last_sql = sql
            # Models may inline a value into SQL while still returning the
            # parameter list from an earlier parameterized query. Do not send
            # parameters when the final SQL has no psycopg placeholders.
            if "%s" not in sql:
                parameters = []
            elif not parameters and sql == generated_sql:
                parameters = last_parameters
            result = await mcp_client.call("execute_sql", {"sql": sql, "parameters": parameters or []})
            if isinstance(result, dict):
                last_execution = result
                last_sql = str(result.get("sql", sql))
            return result

        try:
            result = await agent.run(
                question,
                usage_limits=UsageLimits(
                    request_limit=settings.agent_request_limit,
                    tool_calls_limit=settings.agent_tool_calls_limit,
                ),
            )
        except Exception as exc:
            return Text2SQLResponse(question=question, sql=last_sql, error=str(exc))
        output = getattr(result, "output", None)
        if output is None:
            output = getattr(result, "data", None)
        if isinstance(output, Text2SQLResponse):
            output.sql = str(last_execution.get("sql", output.sql or last_sql))
            if last_execution:
                output.columns = list(last_execution.get("columns", []))
                output.rows = list(last_execution.get("rows", []))
                output.row_count = int(last_execution.get("row_count", len(output.rows)))
            return output
        response = Text2SQLResponse.model_validate(output)
        response.sql = str(last_execution.get("sql", response.sql or last_sql))
        if last_execution:
            response.columns = list(last_execution.get("columns", []))
            response.rows = list(last_execution.get("rows", []))
            response.row_count = int(last_execution.get("row_count", len(response.rows)))
        return response
