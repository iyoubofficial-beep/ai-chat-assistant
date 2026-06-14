"""Shared fixtures and fake SDK clients for the backend test suite.

No real network calls are made: the OpenAI and Anthropic async clients are
replaced with fakes that emit a fixed sequence of streamed text chunks. The
tests therefore pass with NO real API keys present.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

# Canned token streams each fake provider emits, in order.
OPENAI_CHUNKS = ["Hello", " from", " OpenAI"]
ANTHROPIC_CHUNKS = ["Hi", " from", " Claude"]


class _AsyncCM:
    """Minimal async context manager wrapping a stream object."""

    def __init__(self, stream: object) -> None:
        self._stream = stream

    async def __aenter__(self) -> object:
        return self._stream

    async def __aexit__(self, *exc: object) -> bool:
        return False


class _Event:
    def __init__(self, type_: str, delta: str) -> None:
        self.type = type_
        self.delta = delta


class _FakeOpenAIStream:
    """Mimics the OpenAI chat.completions.stream() event iterator."""

    async def __aiter__(self) -> AsyncIterator[_Event]:
        for chunk in OPENAI_CHUNKS:
            yield _Event("content.delta", chunk)


class _FakeOpenAIClient:
    def __init__(self, *args: object, **kwargs: object) -> None:
        self.chat = self
        self.completions = self

    def stream(self, *args: object, **kwargs: object) -> _AsyncCM:
        return _AsyncCM(_FakeOpenAIStream())


class _FakeTextStream:
    async def __aiter__(self) -> AsyncIterator[str]:
        for chunk in ANTHROPIC_CHUNKS:
            yield chunk


class _FakeAnthropicStream:
    def __init__(self) -> None:
        self.text_stream = _FakeTextStream()


class _FakeAnthropicClient:
    def __init__(self, *args: object, **kwargs: object) -> None:
        self.messages = self

    def stream(self, *args: object, **kwargs: object) -> _AsyncCM:
        return _AsyncCM(_FakeAnthropicStream())


@pytest.fixture
def fake_providers(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch both SDK clients and inject dummy API keys."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
    monkeypatch.setattr("app.llm.AsyncOpenAI", _FakeOpenAIClient)
    monkeypatch.setattr("app.llm.AsyncAnthropic", _FakeAnthropicClient)
