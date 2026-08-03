from functools import lru_cache
from urllib.parse import urlsplit, urlunsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    llm_provider: str = Field(default="openai", validation_alias="LLM_PROVIDER")
    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="https://api.openai.com/v1", validation_alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="", validation_alias="OPENAI_MODEL")
    gemini_api_key: str = Field(default="", validation_alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", validation_alias="GEMINI_MODEL")
    openai_max_tokens: int = Field(default=65536, validation_alias="OPENAI_MAX_TOKENS")
    nvidia_reasoning_budget: int = Field(default=8192, validation_alias="NVIDIA_REASONING_BUDGET")
    openai_temperature: float = Field(default=0.1, validation_alias="OPENAI_TEMPERATURE")
    openai_top_p: float = Field(default=0.95, validation_alias="OPENAI_TOP_P")
    agent_request_limit: int = Field(default=16, validation_alias="AGENT_REQUEST_LIMIT")
    agent_tool_calls_limit: int = Field(default=10, validation_alias="AGENT_TOOL_CALLS_LIMIT")
    mcp_server_url: str = Field(default="http://mcp-engine:8000/mcp", validation_alias="MCP_SERVER_URL")
    ui_host: str = Field(default="0.0.0.0", validation_alias="UI_HOST")
    ui_port: int = Field(default=5000, validation_alias="UI_PORT")
    mcp_max_rows: int = Field(default=500, validation_alias="MCP_MAX_ROWS")

    model_config = SettingsConfigDict(extra="ignore")

    def validate_llm(self) -> None:
        missing = []
        if self.llm_provider == "openai":
            if not self.openai_api_key:
                missing.append("OPENAI_API_KEY")
            if not self.openai_model:
                missing.append("OPENAI_MODEL")
        elif self.llm_provider == "gemini":
            if not self.gemini_api_key:
                missing.append("GEMINI_API_KEY")
            if not self.gemini_model:
                missing.append("GEMINI_MODEL")
        else:
            raise RuntimeError("Unsupported LLM_PROVIDER; use 'openai' or 'gemini'")
        if missing:
            raise RuntimeError(f"Missing LLM configuration: {', '.join(missing)}")

    @property
    def openai_provider_base_url(self) -> str:
        """Return the provider root expected by the OpenAI-compatible client."""
        parts = urlsplit(self.openai_base_url.rstrip("/"))
        path = parts.path
        if path.endswith("/chat/completions"):
            path = path[: -len("/chat/completions")]
        return urlunsplit((parts.scheme, parts.netloc, path.rstrip("/"), parts.query, parts.fragment))


@lru_cache
def get_settings() -> Settings:
    return Settings()
