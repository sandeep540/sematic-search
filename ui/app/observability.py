from __future__ import annotations

import os

import logfire


def configure_observability() -> None:
    """Configure optional Logfire telemetry without blocking local development."""
    logfire.configure(
        send_to_logfire="if-token-present",
        service_name=os.getenv("LOGFIRE_SERVICE_NAME", "retail-plm-ui"),
        advanced=logfire.AdvancedOptions(
            base_url=os.getenv("LOGFIRE_BASE_URL", "https://logfire-us.pydantic.dev")
        ),
    )
    logfire.instrument_pydantic_ai()
    logfire.instrument_httpx()
