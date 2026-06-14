"""Unit tests for the provider-agnostic LLM wrapper (mocked SDKs)."""

from __future__ import annotations

import pytest

from app.llm import (
    DEFAULT_MODELS,
    LLMConfigError,
    resolve_model,
    stream_chat,
)
from app.models import Message, Provider
from tests.conftest import ANTHROPIC_CHUNKS, OPENAI_CHUNKS

_MESSAGES = [Message(role="user", content="hi there")]


def test_resolve_model_falls_back_to_default() -> None:
    assert resolve_model(Provider.openai, None) == DEFAULT_MODELS[Provider.openai]
    assert resolve_model(Provider.anthropic, "custom-model") == "custom-model"


async def test_stream_chat_openai_yields_all_chunks(fake_providers: None) -> None:
    chunks = [
        c async for c in stream_chat(Provider.openai, "gpt-4o-mini", _MESSAGES)
    ]
    assert chunks == OPENAI_CHUNKS
    assert "".join(chunks) == "Hello from OpenAI"


async def test_stream_chat_anthropic_yields_all_chunks(fake_providers: None) -> None:
    chunks = [
        c
        async for c in stream_chat(
            Provider.anthropic, "claude-3-5-haiku-latest", _MESSAGES
        )
    ]
    assert chunks == ANTHROPIC_CHUNKS
    assert "".join(chunks) == "Hi from Claude"


async def test_stream_chat_missing_key_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(LLMConfigError):
        async for _ in stream_chat(Provider.openai, "gpt-4o-mini", _MESSAGES):
            pass
