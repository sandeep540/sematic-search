# Retail PLM with PostgreSQL 18

Minimal PostgreSQL 18 project with no extensions or add-ons.

The schema also includes a simple retail PLM model:

- `seasons` contain seasonal product assortments, timing, ownership, and season type.
- `products` belong to a season and represent a style with brand, gender, target cost, and launch date.
- `color_skus` are product color variants with size, barcode, material, and sellable SKU details.
- `vendors` represent suppliers with contact, address, country, and payment information.
- `quote_sheets` connect vendors to color-SKUs with cost, currency, Incoterm, freight, MOQ, and lead-time details.

Relationships: `seasons 1--many products 1--many color_skus`; `vendors 1--many quote_sheets`; and `color_skus 1--many quote_sheets`.

Semantic model definitions are in the [`sematic/`](/Users/sandeep/python/sematic-search/sematic) directory, with one YAML file per entity.

## Visual references

- [Retail PLM ER model](retail-plm-er.svg)
- [Retail PLM semantic-search architecture](retail-plm-architecture.svg)

![Retail PLM ER model](retail-plm-er.svg)

![Retail PLM semantic-search architecture](retail-plm-architecture.svg)

## Make commands

Run `make help` to see the Docker Compose commands. Common commands are:

```sh
make up-build
make logs-ui
make logs-mcp
make db-shell
make down
```

## Semantic-layer MCP engine

The Compose stack includes an MCP engine at `http://localhost:8000/mcp`. It loads the YAML semantic layer and connects to PostgreSQL using the internal `postgres` service. It exposes these tools:

- `discover_entities`
- `describe_entity`
- `list_fields`
- `discover_relationships`
- `generate_sql`
- `execute_sql`

`execute_sql` is restricted to read-only `SELECT`, `WITH`, and `EXPLAIN` statements, with a 10-second statement timeout and configurable row limit.

## Text2SQL UI

The separate FastAPI + Jinja2 + HTMX UI runs at [http://localhost:8080](http://localhost:8080). Configure the OpenAI-compatible provider before starting the stack:

```sh
cp ui/.env.example ui/.env
# edit ui/.env and set OPENAI_API_KEY
docker compose up -d --build
```

The UI sends natural-language questions through Pydantic AI and the MCP semantic layer, then displays the generated SQL and read-only results without a full-page reload.

The LLM provider is selected with `LLM_PROVIDER` in `ui/.env`:

```env
# NVIDIA/OpenAI-compatible endpoint
LLM_PROVIDER=openai
OPENAI_API_KEY=
OPENAI_BASE_URL=https://integrate.api.nvidia.com/v1
OPENAI_MODEL=nvidia/nemotron-3-nano-omni-30b-a3b-reasoning

# Or Gemini Developer API using google-genai
LLM_PROVIDER=gemini
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
```

Only the selected provider requires credentials. The Gemini path uses the
official `google-genai` SDK through Pydantic AI's `GoogleModel` integration.

### Logfire observability

The UI service is instrumented for FastAPI requests, Pydantic AI runs, and HTTPX
calls. The MCP service is instrumented for PostgreSQL queries. Telemetry is sent
to the `sandeep540/semantic-search` Logfire project when `LOGFIRE_TOKEN` is set;
the services continue to run normally without a token.

Set `LOGFIRE_TOKEN` in the root `.env` for the MCP service and in `ui/.env` for
the UI service, then restart the stack:

```sh
docker compose up -d --build --force-recreate mcp-engine ui
```

Submit a Text2SQL request and open the project's Live view. Filter by service
`retail-plm-ui` or `retail-plm-mcp` to follow the request, model/tool spans, and
database query. The configured Logfire endpoint is
`https://logfire-us.pydantic.dev`.

NVIDIA NIM is configured as an OpenAI-compatible provider. Use the provider root
URL (`https://integrate.api.nvidia.com/v1`); the client appends
`/chat/completions` itself. The UI also normalizes a mistakenly configured full
chat-completions URL.

The selected Nemotron model must support OpenAI tool/function calling for the
MCP-backed Text2SQL flow. NVIDIA's model-specific API documentation does not
advertise `tools` for every hosted model, so switch `OPENAI_MODEL` to a model
whose NVIDIA API page explicitly supports tools if the request is rejected for
that reason.

## Start PostgreSQL and create the schema

```sh
cp .env.example .env
docker compose up -d
```

pgAdmin is also started by Compose at [http://localhost:5050](http://localhost:5050). Sign in with `PGADMIN_DEFAULT_EMAIL` and `PGADMIN_DEFAULT_PASSWORD` from `.env`. The `PostgreSQL 18` server is preconfigured automatically using the internal Compose hostname `postgres`.

The default pgpass entry uses the default `POSTGRES_PASSWORD=postgres`. If you change `POSTGRES_PASSWORD` in `.env`, update `pgadmin/pgpass` to match.

The Compose startup hooks automatically run `schema.sql` and `seed_data.sql` when the PostgreSQL data volume is initialized. The seed script creates 80 synthetic rows in each PLM table.

Docker initialization scripts run only for a new data volume. To recreate the database and run the schema plus synthetic data scripts again:

```sh
docker compose down -v
docker compose up -d
```

The Compose service also includes a healthcheck and persists data in the `postgres_data` volume.

## Connect to PostgreSQL

```sh
docker compose exec postgres psql -U postgres -d semantic_search
```

Example PLM data:

```sql
INSERT INTO seasons (code, name) VALUES ('SS26', 'Spring/Summer 2026');
INSERT INTO vendors (code, name, country) VALUES ('V001', 'Example Manufacturing', 'IN');

INSERT INTO products (season_id, style_number, name, category)
VALUES (1, 'TSH-001', 'Classic T-Shirt', 'Tops');

INSERT INTO color_skus (product_id, sku, color_code, color_name)
VALUES (1, 'TSH-001-BLK-S', 'BLK', 'Black');

INSERT INTO quote_sheets
    (quote_number, color_sku_id, vendor_id, quoted_cost, currency, minimum_order_quantity, lead_time_days)
VALUES
    ('Q-2026-0001', 1, 1, 4.25, 'USD', 500, 45);
```

To stop the database while preserving data:

```sh
docker compose down
```
