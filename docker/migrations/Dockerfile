# syntax=docker/dockerfile:1.7

FROM python:3.12-slim-bookworm AS build

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

COPY apps/evaluation/pyproject.toml apps/evaluation/uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-default-groups --no-install-project


FROM python:3.12-slim-bookworm

RUN groupadd --system app \
 && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    MIGRATIONS_DIR=/app/migrations

WORKDIR /app

COPY --from=build /opt/venv /opt/venv
COPY apps/evaluation/src ./src
COPY migrations ./migrations

USER app

CMD ["python", "-m", "src.migrate"]