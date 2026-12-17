# Image for the AML API (decision 021).
# Installs only the api dependency group, pinned by uv.lock, so the image
# holds FastAPI, Uvicorn and the BigQuery client and nothing from dbt,
# Dagster or Streamlit. Build context is the repository root.

FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.17 /uv /bin/uv

WORKDIR /app

# Dependencies first, so they are cached until uv.lock changes
COPY pyproject.toml uv.lock ./
RUN uv export --locked --only-group api --no-emit-project --no-hashes -o requirements.txt \
    && uv pip install --system --no-cache -r requirements.txt

COPY api ./api

# Run as an unprivileged user
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8080"]
