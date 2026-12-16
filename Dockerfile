FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.29 /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY src/ src/
COPY wsgi.py ./
COPY deployment/schema.sql deployment/seed.py deployment/
RUN install -d -o 10001 -g 10001 -m 0700 /app/instance

USER 10001:10001
EXPOSE 8000
CMD ["/app/.venv/bin/gunicorn", "--no-control-socket", "--bind", "0.0.0.0:8000", "wsgi:app"]
