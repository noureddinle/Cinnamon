from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.inferance.vllm.client import vllm_client
from app.src.vector.connection import vector_database

logger = logging.getLogger(__name__)


@asynccontextmanager
async def manage_lifespan(app: FastAPI) -> AsyncIterator[None]:
    del app
    try:
        await vector_database.connect()
        logger.info("AI service started.")
        yield
    finally:
        try:
            await vector_database.close()
        finally:
            await vllm_client.close()
        logger.info("AI service stopped.")
