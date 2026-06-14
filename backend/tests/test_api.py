"""Endpoint tests for the FastAPI app (mocked providers, SSE parsing)."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import ANTHROPIC_CHUNKS, OPENAI_CHUNKS

client = TestClient(app)


def _tokens_from_sse(body: str) -> tuple[list[str], bool]:
    """Parse an SSE response body into (tokens, saw_done)."""
    tokens: list[str] = []
    saw_done = False
    for line in body.splitlines():
        if not line.startswith("data: "):
            continue
        payload = line[len("data: ") :]
        if payload == "[DONE]":
            saw_done = True
            continue
        data = json.loads(payload)
        if "token" in data:
            tokens.append(data["token"])
    return tokens, saw_done


def test_health_reports_provider_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["providers"] == {"openai": True, "anthropic": False}


def test_chat_streams_openai_tokens_then_done(fake_providers: None) -> None:
    resp = client.post(
        "/chat",
        json={
            "provider": "openai",
            "messages": [{"role": "user", "content": "hello"}],
        },
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    tokens, saw_done = _tokens_from_sse(resp.text)
    assert tokens == OPENAI_CHUNKS
    assert saw_done


def test_chat_streams_anthropic_tokens(fake_providers: None) -> None:
    resp = client.post(
        "/chat",
        json={
            "provider": "anthropic",
            "messages": [{"role": "user", "content": "hello"}],
        },
    )
    assert resp.status_code == 200
    tokens, saw_done = _tokens_from_sse(resp.text)
    assert "".join(tokens) == "Hi from Claude"
    assert saw_done


def test_chat_emits_error_frame_when_key_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    resp = client.post(
        "/chat",
        json={
            "provider": "openai",
            "messages": [{"role": "user", "content": "hello"}],
        },
    )
    assert resp.status_code == 200
    assert "OPENAI_API_KEY is not set" in resp.text
    assert "[DONE]" in resp.text


def test_chat_rejects_empty_messages() -> None:
    resp = client.post("/chat", json={"provider": "openai", "messages": []})
    assert resp.status_code == 422
