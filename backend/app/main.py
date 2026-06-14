"""FastAPI application exposing a streaming chat endpoint.

Responses are delivered as Server-Sent Events (SSE): each token arrives as a
``data:`` line, and the stream ends with a ``data: [DONE]`` sentinel so the
frontend knows when the assistant has finished.
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .llm import LLMConfigError, resolve_model, stream_chat
from .models import ChatRequest

app = FastAPI(
    title="AI Chat Assistant API",
    description="Streaming chat across OpenAI and Anthropic Claude.",
    version="1.0.0",
)

# Allow the Next.js dev server (and any extra origins from env) to call us.
_default_origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
_extra = os.environ.get("CORS_ORIGINS", "")
_origins = _default_origins + [o.strip() for o in _extra.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _sse(data: str) -> str:
    """Format a single Server-Sent Events frame."""
    return f"data: {data}\n\n"


async def _event_stream(request: ChatRequest) -> AsyncIterator[str]:
    """Yield SSE frames: one JSON token per chunk, then a DONE sentinel."""
    model = resolve_model(request.provider, request.model)
    try:
        async for chunk in stream_chat(request.provider, model, request.messages):
            yield _sse(json.dumps({"token": chunk}))
    except LLMConfigError as exc:
        yield _sse(json.dumps({"error": str(exc)}))
    except Exception as exc:  # noqa: BLE001 - surface provider errors to the client
        yield _sse(json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
    finally:
        yield _sse("[DONE]")


@app.get("/health")
async def health() -> dict[str, object]:
    """Liveness probe and a hint at which providers are configured."""
    return {
        "status": "ok",
        "providers": {
            "openai": bool(os.environ.get("OPENAI_API_KEY")),
            "anthropic": bool(os.environ.get("ANTHROPIC_API_KEY")),
        },
    }


@app.post("/chat")
async def chat(request: ChatRequest) -> StreamingResponse:
    """Stream an assistant reply for the given conversation."""
    return StreamingResponse(
        _event_stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable proxy buffering for live tokens
        },
    )
