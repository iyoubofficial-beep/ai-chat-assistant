"""Provider-agnostic streaming wrapper around OpenAI and Anthropic.

The rest of the app only talks to :func:`stream_chat`, which yields plain text
chunks. Swapping or adding a provider means touching this module alone.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from .models import Message, Provider

# Sensible, currently-available defaults. Callers may override via the request.
DEFAULT_MODELS: dict[Provider, str] = {
    Provider.openai: "gpt-4o-mini",
    Provider.anthropic: "claude-3-5-haiku-latest",
}

# Cap output so a runaway response can't stream forever.
MAX_OUTPUT_TOKENS = 1024


class LLMConfigError(RuntimeError):
    """Raised when a provider is selected without its API key configured."""


def resolve_model(provider: Provider, model: str | None) -> str:
    """Return the requested model, or the provider default when unset."""
    return model or DEFAULT_MODELS[provider]


async def _stream_openai(
    model: str, messages: list[Message]
) -> AsyncIterator[str]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise LLMConfigError("OPENAI_API_KEY is not set")

    client = AsyncOpenAI(api_key=api_key)
    payload = [{"role": m.role, "content": m.content} for m in messages]
    async with client.chat.completions.stream(
        model=model,
        messages=payload,
        max_tokens=MAX_OUTPUT_TOKENS,
    ) as stream:
        async for event in stream:
            if event.type == "content.delta" and event.delta:
                yield event.delta


async def _stream_anthropic(
    model: str, messages: list[Message]
) -> AsyncIterator[str]:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise LLMConfigError("ANTHROPIC_API_KEY is not set")

    client = AsyncAnthropic(api_key=api_key)
    payload = [{"role": m.role, "content": m.content} for m in messages]
    async with client.messages.stream(
        model=model,
        messages=payload,
        max_tokens=MAX_OUTPUT_TOKENS,
    ) as stream:
        async for text in stream.text_stream:
            if text:
                yield text


async def stream_chat(
    provider: Provider, model: str, messages: list[Message]
) -> AsyncIterator[str]:
    """Stream the assistant reply one text chunk at a time.

    Dispatches to the right provider. Raises :class:`LLMConfigError` if the
    selected provider has no API key configured.
    """
    if provider is Provider.openai:
        async for chunk in _stream_openai(model, messages):
            yield chunk
    elif provider is Provider.anthropic:
        async for chunk in _stream_anthropic(model, messages):
            yield chunk
    else:  # pragma: no cover - guarded by the Provider enum
        raise LLMConfigError(f"Unsupported provider: {provider}")
