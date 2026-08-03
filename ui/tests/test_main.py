import httpx
import pytest

from ui.app.agent import Text2SQLResponse
from ui.app.main import app
from ui.app.mcp_client import MCPClientError


@pytest.mark.asyncio
async def test_empty_query_returns_validation_partial():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/query", data={"question": ""})

    assert response.status_code == 200
    assert "Enter a question to run." in response.text


@pytest.mark.asyncio
async def test_successful_query_renders_sql_and_results(monkeypatch):
    async def fake_run(question, settings):
        return Text2SQLResponse(
            question=question,
            sql="SELECT style_number FROM products LIMIT 1",
            columns=["style_number"],
            rows=[{"style_number": "STYLE-001"}],
            row_count=1,
            explanation="One product was found.",
        )

    monkeypatch.setattr("ui.app.main.run_text2sql", fake_run)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/query", data={"question": "Show one product"})

    assert response.status_code == 200
    assert "SELECT style_number FROM products LIMIT 1" in response.text
    assert "SQL Query" in response.text
    assert "Time taken:" in response.text
    assert "STYLE-001" in response.text


@pytest.mark.asyncio
async def test_mcp_failure_renders_user_facing_error(monkeypatch):
    async def fake_run(question, settings):
        raise MCPClientError("MCP server is unavailable")

    monkeypatch.setattr("ui.app.main.run_text2sql", fake_run)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/query", data={"question": "Show products"})

    assert response.status_code == 200
    assert "MCP server is unavailable" in response.text
