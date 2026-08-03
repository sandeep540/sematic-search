FROM python:3.14-slim

WORKDIR /app

# Install dependencies in a stable layer so source changes do not invalidate it.
COPY pyproject.toml ./
RUN pip install --no-cache-dir uv \
    && uv pip install --system \
        "mcp>=1.12.0,<2" \
        "logfire[psycopg]>=4.39.0" \
        "psycopg[binary]>=3.2.9" \
        "pyyaml>=6.0.2" \
    && python -c "from mcp.server.fastmcp import FastMCP; print('MCP SDK loaded')"

# Copy the application and semantic layer after dependencies.
COPY app ./app
COPY sematic ./sematic

ENV SEMANTIC_DIR=/app/sematic
ENV MCP_TRANSPORT=streamable-http

EXPOSE 8000

CMD ["python", "-m", "app.server"]
