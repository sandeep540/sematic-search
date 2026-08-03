import pytest

from ui.app.mcp_client import MCPClient, MCPClientError


def test_mcp_client_rejects_mutating_sql():
    with pytest.raises(MCPClientError):
        MCPClient("http://mcp.test/mcp")._assert_read_only("DELETE FROM products")


def test_mcp_client_accepts_single_read_only_statement():
    MCPClient("http://mcp.test/mcp")._assert_read_only("SELECT * FROM products")
    MCPClient("http://mcp.test/mcp")._assert_read_only("WITH rows AS (SELECT 1) SELECT * FROM rows")


def test_mcp_client_rejects_multiple_statements():
    with pytest.raises(MCPClientError):
        MCPClient("http://mcp.test/mcp")._assert_read_only("SELECT 1; SELECT 2")


def test_mcp_client_parses_structured_tool_result():
    class TextBlock:
        text = '{"rows": [{"id": 1}]}'

    class Result:
        content = [TextBlock()]
        structuredContent = None

    assert MCPClient._structured_result(Result()) == {"rows": [{"id": 1}]}
