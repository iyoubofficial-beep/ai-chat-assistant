"""Pydantic request/response models for the chat API."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Provider(str, Enum):
    """Supported LLM providers."""

    openai = "openai"
    anthropic = "anthropic"


class Message(BaseModel):
    """A single turn in the conversation."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    """Payload for the POST /chat endpoint."""

    provider: Provider = Provider.openai
    model: str | None = Field(
        default=None,
        description="Model id. Falls back to the provider default when omitted.",
    )
    messages: list[Message] = Field(..., min_length=1)

    def conversation(self) -> list[dict[str, str]]:
        """Return the messages as plain dicts for the SDK clients."""
        return [{"role": m.role, "content": m.content} for m in self.messages]
