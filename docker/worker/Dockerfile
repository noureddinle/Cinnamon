# syntax=docker/dockerfile:1.7

ARG CUDA_IMAGE=nvidia/cuda:12.8.1-cudnn-runtime-ubuntu24.04

FROM ${CUDA_IMAGE} AS build

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3.12 ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=python3.12 \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

COPY apps/evaluation/pyproject.toml apps/evaluation/uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-default-groups --no-install-project \
      --extra asr --extra speakers --extra embeddings --extra llm --extra rag --extra gcp


FROM ${CUDA_IMAGE}

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3.12 ffmpeg libsndfile1 ca-certificates \
 && rm -rf /var/lib/apt/lists/*

RUN groupadd --system app \
 && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/models/huggingface

WORKDIR /app

COPY --from=build /opt/venv /opt/venv
COPY apps/evaluation/src ./src

RUN mkdir -p /models && chown app:app /models

USER app

CMD ["python", "-m", "src.jobs.consume"]