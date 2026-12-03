from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest

from app.src.core.exceptions import IntegrationError, InvalidAudioError
from src.inferance.transcription import session
from src.inferance.vllm import streaming
from src.inferance.vllm.builder import build_chat_request
from app.src.jobs import audio
from app.src.jobs.failure import is_retryable_job_failure
from app.src.schemas.llm import ChatMessage, LLMRequest, MessageRole, ToolCall


def test_plain_and_tool_messages_serialize_for_vllm():
    request = LLMRequest(
        messages=[
            ChatMessage(role=MessageRole.USER, content="hello"),
            ChatMessage(
                role=MessageRole.ASSISTANT,
                tool_calls=[ToolCall(id="call1", name="lookup", arguments={"q": "hello"})],
            ),
            ChatMessage(role=MessageRole.TOOL, tool_call_id="call1", content="found"),
        ]
    )
    messages = build_chat_request(request)["messages"]
    assert messages[0] == {"role": "user", "content": "hello"}
    assert messages[1]["tool_calls"][0]["function"]["arguments"] == '{"q":"hello"}'
    assert messages[2]["tool_call_id"] == "call1"


@pytest.mark.asyncio
async def test_streaming_preserves_usage_after_finish(monkeypatch):
    frames = [
        {"choices": [{"delta": {"content": "hello"}, "finish_reason": None}]},
        {"choices": [{"delta": {}, "finish_reason": "stop"}]},
        {"choices": [], "usage": {"prompt_tokens": 5, "completion_tokens": 1}},
    ]
    body = "".join(f"data: {json.dumps(frame)}\n\n" for frame in frames) + "data: [DONE]\n\n"
    transport = httpx.MockTransport(lambda request: httpx.Response(200, text=body))
    async with httpx.AsyncClient(transport=transport, base_url="http://llm/v1/") as client:
        monkeypatch.setattr(streaming.vllm_client, "_client", client)
        events = [
            event
            async for event in streaming.stream_chat(
                LLMRequest(messages=[ChatMessage(role=MessageRole.USER, content="hello")])
            )
        ]
    assert [event.type for event in events] == ["text", "done", "usage"]
    assert events[-1].usage.input_tokens == 5


def test_storage_timeouts_remain_retryable(monkeypatch, tmp_path):
    class Blob:
        def download_to_filename(self, path):
            raise TimeoutError("temporary storage failure")

    class Storage:
        def bucket(self, name):
            return self

        def blob(self, name):
            return Blob()

    monkeypatch.setattr(audio, "get_storage_client", Storage)
    with pytest.raises(IntegrationError) as error:
        audio._download_sync("test-bucket", "audio.wav", tmp_path / "audio.wav")
    assert is_retryable_job_failure(error.value)


@pytest.mark.asyncio
async def test_pcm_windows_preserve_sequence_and_time_offsets(monkeypatch):
    calls = []

    class Whisper:
        def transcribe(self, waveform, **options):
            calls.append(len(waveform))
            return iter([SimpleNamespace(text="hello")]), None

    monkeypatch.setattr(session, "get_whisper_model", Whisper)
    transcriber = session.TranscriptionSession(session_id="s1", flush_seconds=0.5)
    assert await transcriber.add_audio(b"\x00\x00" * 4000) is None
    first = await transcriber.add_audio(b"\x00\x00" * 4000)
    assert (first.sequence, first.start, first.end, first.is_final) == (0, 0, 0.5, True)
    await transcriber.add_audio(b"\x00\x00" * 1600)
    last = await transcriber.close()
    assert (last.sequence, last.start, last.end) == (1, 0.5, 0.6)
    assert calls == [8000, 1600]
    assert await transcriber.close() is None


@pytest.mark.asyncio
async def test_incomplete_pcm_sample_is_rejected():
    transcriber = session.TranscriptionSession(session_id="s1")
    with pytest.raises(InvalidAudioError):
        await transcriber.add_audio(b"\x00")
