from __future__ import annotations

import asyncio
import gzip
import json
import os
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

import asyncpg
import httpx
import numpy as np
import pytest
import pytest_asyncio
from conftest import MIGRATIONS, wire_contract
from pydantic import SecretStr

from src.chunking import token as chunk_token
from src.core.config import settings
from src.embedding import documents
from src.inference.transcription import transcriber
from src.inference.vllm import tokenizer
from src.jobs import worker
from src.jobs.queue import enqueue_job, job_queue
from src.schemas.jobs import MeetingProcessingArtifact
from src.schemas.vector import VectorSearchRequest
from src.speaker import detect
from src.vector.connection import vector_database
from src.vector.search import search_chunks

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def database(job, monkeypatch):
    url = os.environ.get("CINNAMON_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CINNAMON_TEST_DATABASE_URL to enable disposable PostgreSQL tests")
    # Create/drop only a database whose name is generated here. Existing tables
    # in the supplied administration database are never migrated or truncated.
    name = "cinnamon_check_" + uuid4().hex
    admin = await asyncpg.connect(url)
    await admin.execute(f'CREATE DATABASE "{name}"')
    parsed = urlsplit(url)
    dsn = urlunsplit(parsed._replace(path="/" + name))
    connection = None
    try:
        connection = await asyncpg.connect(dsn)
        for migration in sorted(MIGRATIONS.glob("*.sql")):
            await connection.execute(migration.read_text())
        user_id = uuid4()
        await connection.execute(
            "INSERT INTO users(id,email,display_name) VALUES($1,'test@example.com','Test')", user_id
        )
        await connection.execute(
            "INSERT INTO workspaces(id,owner_user_id,name,slug) VALUES($1,$2,'Test','test')",
            job.workspace_id,
            user_id,
        )
        await connection.execute(
            "INSERT INTO meetings(id,workspace_id,title) VALUES($1,$2,'Planning')",
            job.meeting_id,
            job.workspace_id,
        )
        monkeypatch.setattr(settings, "vector_database_url", SecretStr(dsn))
        monkeypatch.setattr(settings, "jobs_database_url", SecretStr(dsn))
        await job_queue.connect()
        await vector_database.connect()
        yield connection
    finally:
        await vector_database.close()
        await job_queue.close()
        if connection is not None:
            await connection.close()
        await admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
        await admin.close()


@pytest_asyncio.fixture
async def models(monkeypatch):
    class Whisper:
        def transcribe(self, path, **options):
            return iter(
                [SimpleNamespace(id=0, start=0, end=2, text="Ship on Friday.", words=[])]
            ), SimpleNamespace(language="en", language_probability=0.99, duration=2)

    class Annotation:
        def itertracks(self, **options):
            return iter([(SimpleNamespace(start=0, end=2), None, "speaker-A")])

    class Tokenizer:
        def __call__(self, text, **kwargs):
            return {"input_ids": self.encode(text)}

        def encode(self, text, **kwargs):
            return [ord(c) for c in text]

        def decode(self, values, **kwargs):
            return "".join(chr(c) for c in values)

        def apply_chat_template(self, messages, **kwargs):
            return self.encode(" ".join(m["content"] for m in messages))

    class Embeddings:
        tokenizer = Tokenizer()

        def encode_document(self, texts, **kwargs):
            rows = np.zeros((len(texts), 1024), dtype=np.float32)
            rows[:, 0] = 1
            return rows

    payloads = {
        "meeting_title": {"title": "Release planning"},
        "meeting_summary": {
            "overview": "Ship on Friday.",
            "key_points": ["Friday"],
            "source_segment_ids": [0],
        },
        "meeting_decisions": {
            "decisions": [{"decision": "Ship on Friday.", "source_segment_ids": [0]}]
        },
        "meeting_action_items": {
            "action_items": [{"task": "Ship release", "assignee": "Ada", "source_segment_ids": [0]}]
        },
        "meeting_topics": {
            "topics": [{"name": "Release", "summary": "Friday", "source_segment_ids": [0]}]
        },
    }
    requests = []

    def vllm(request):
        body = json.loads(request.content)
        name = body["response_format"]["json_schema"]["name"]
        requests.append(name)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": json.dumps(payloads[name])}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 8},
            },
        )

    monkeypatch.setattr(transcriber, "get_whisper_model", Whisper)
    monkeypatch.setattr(
        detect,
        "get_speaker_pipeline",
        lambda: lambda *args, **kwargs: SimpleNamespace(exclusive_speaker_diarization=Annotation()),
    )
    monkeypatch.setattr(documents, "get_embedding_model", Embeddings)
    monkeypatch.setattr(chunk_token, "get_embedding_model", Embeddings)
    chunk_token.get_chunk_tokenizer.cache_clear()
    monkeypatch.setattr(tokenizer, "get_llm_tokenizer", Tokenizer)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(vllm), base_url="http://llm/v1/"
    ) as client:
        monkeypatch.setattr(worker.vllm_client, "_client", client)
        yield requests
    chunk_token.get_chunk_tokenizer.cache_clear()


@pytest.mark.asyncio
async def test_meeting_job_persists_vectors_artifact_and_completion(
    database, models, job, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "jobs_result_directory", tmp_path / "results")
    assert await enqueue_job(database, job)

    claimed = await job_queue.claim()
    assert claimed is not None
    await worker._run_job(claimed)

    row = await database.fetchrow("SELECT * FROM ai_job_executions WHERE job_id=$1", job.job_id)
    assert row["status"] == "completed"
    path = Path(urlsplit(row["result_uri"]).path)
    payload = await asyncio.to_thread(path.read_bytes)
    artifact = MeetingProcessingArtifact.model_validate_json(gzip.decompress(payload))
    assert artifact.transcript.segments[0].speaker == "SPEAKER_00"
    assert artifact.analysis.summary.source_segment_ids == [0]
    assert artifact.analysis.action_items[0].task == "Ship release"
    wire_contract(MeetingProcessingArtifact, artifact.model_dump(mode="json"))
    assert sorted(models) == sorted(
        [
            "meeting_title",
            "meeting_summary",
            "meeting_decisions",
            "meeting_action_items",
            "meeting_topics",
        ]
    )
    assert (
        await database.fetchval(
            "SELECT COUNT(*) FROM meeting_vector_chunks WHERE meeting_id=$1", job.meeting_id
        )
        == artifact.indexed_chunks
        == 1
    )
    results = await search_chunks(
        VectorSearchRequest(workspace_id=job.workspace_id, query_embedding=[1.0] + [0.0] * 1023)
    )
    assert results.results[0].segment_ids == [0]
    assert results.results[0].score > 0.99
    # A completed job is never claimed again, so models do not run twice.
    assert await job_queue.claim() is None
    assert len(models) == 5
