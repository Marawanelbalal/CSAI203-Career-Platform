FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.29 /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1 PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY src/ src/
COPY wsgi.py ./
COPY deployment/schema.sql deployment/seed.py deployment/
RUN install -d -o 10001 -g 10001 -m 0700 /app/instance

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3).close()"]
CMD ["sh", "-c", "flask --app wsgi:app init-db && exec gunicorn --no-control-socket --bind 0.0.0.0:8000 wsgi:app"]
