from __future__ import annotations

import json
import re
from contextlib import AsyncExitStack
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


class MCPClientError(RuntimeError):
    """Raised when the UI cannot communicate with the semantic-layer MCP server."""


class MCPClient:
    def __init__(self, server_url: str, max_rows: int = 500) -> None:
        self.server_url = server_url
        self.max_rows = max_rows
        self._stack: AsyncExitStack | None = None
        self._session: ClientSession | None = None

    async def __aenter__(self) -> "MCPClient":
        self._stack = AsyncExitStack()
        try:
            read_stream, write_stream, _ = await self._stack.enter_async_context(
                streamable_http_client(self.server_url)
            )
            self._session = await self._stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )
            await self._session.initialize()
            return self
        except Exception as exc:
            await self.__aexit__(type(exc), exc, exc.__traceback__)
            raise MCPClientError(f"Unable to connect to MCP server: {exc}") from exc

    async def __aexit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self._stack is not None:
            await self._stack.aclose()
        self._stack = None
        self._session = None

    async def call(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        if self._session is None:
            raise MCPClientError("MCP client is not connected")
        if name == "execute_sql":
            sql = str((arguments or {}).get("sql", ""))
            self._assert_read_only(sql)
        try:
            result = await self._session.call_tool(name, arguments or {})
        except Exception as exc:
            raise MCPClientError(f"MCP tool '{name}' failed: {exc}") from exc
        if getattr(result, "isError", False) or getattr(result, "is_error", False):
            raise MCPClientError(self._content_text(result) or f"MCP tool '{name}' returned an error")
        return self._structured_result(result)

    def _assert_read_only(self, sql: str) -> None:
        normalized = sql.strip().lower()
        if not re.match(r"^(select|with|explain)\b", normalized):
            raise MCPClientError("Only read-only SELECT, WITH, and EXPLAIN queries are allowed")
        if ";" in sql.rstrip().rstrip(";"):
            raise MCPClientError("Only one SQL statement is allowed")

    @staticmethod
    def _structured_result(result: Any) -> Any:
        structured = getattr(result, "structuredContent", None)
        if structured is None:
            structured = getattr(result, "structured_content", None)
        if structured is not None:
            return structured
        text = MCPClient._content_text(result)
        if not text:
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text

    @staticmethod
    def _content_text(result: Any) -> str:
        parts = []
        for content in getattr(result, "content", []) or []:
            text = getattr(content, "text", None)
            if text:
                parts.append(text)
        return "\n".join(parts)
