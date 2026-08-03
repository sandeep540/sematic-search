FROM python:3.14-slim

WORKDIR /workspace

# Dependency layer: source changes do not invalidate the UI environment.
COPY ui/pyproject.toml ui/pyproject.toml
RUN pip install --no-cache-dir uv \
    && uv sync --project ui --no-install-project

COPY ui/app ui/app
COPY ui/templates ui/templates
COPY ui/static ui/static
COPY ui/pyproject.toml ui/pyproject.toml

RUN test -x /workspace/ui/.venv/bin/uvicorn

ENV PATH="/workspace/ui/.venv/bin:$PATH"
ENV PYTHONPATH=/workspace
ENV UI_HOST=0.0.0.0
ENV UI_PORT=5000

EXPOSE 5000

CMD ["uvicorn", "ui.app.main:app", "--host", "0.0.0.0", "--port", "5000"]
