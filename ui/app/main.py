from __future__ import annotations

import time
from pathlib import Path

import logfire
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .agent import Text2SQLResponse, run_text2sql
from .config import get_settings
from .mcp_client import MCPClientError
from .observability import configure_observability


BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app = FastAPI(title="Retail PLM Text2SQL")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
configure_observability()
logfire.instrument_fastapi(app)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="index.html", context={"result": None})


@app.post("/query", response_class=HTMLResponse)
async def query(request: Request, question: str = Form(default="")) -> HTMLResponse:
    question = question.strip()
    if not question:
        result = Text2SQLResponse(question="", error="Enter a question to run.")
        return templates.TemplateResponse(request=request, name="partials/result.html", context={"result": result})

    started = time.perf_counter()
    try:
        result = await run_text2sql(question, get_settings())
    except (RuntimeError, MCPClientError, ValueError) as exc:
        result = Text2SQLResponse(question=question, error=str(exc))
    except Exception:
        result = Text2SQLResponse(
            question=question,
            error="The query could not be completed. Check the UI and MCP container logs.",
        )
    result.elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    logfire.info(
        "Final Text2SQL response: {result}",
        result={
            "sql": result.sql,
            "columns": result.columns,
            "rows": result.rows,
            "row_count": result.row_count,
            "error": result.error,
            "elapsed_ms": result.elapsed_ms,
        },
    )
    return templates.TemplateResponse(request=request, name="partials/result.html", context={"result": result})
