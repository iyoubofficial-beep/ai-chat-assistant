# AI Chat Assistant

> A full-stack AI chat app with real-time streaming responses, switchable between **OpenAI** and **Anthropic Claude** from a single dropdown.

[![CI](https://github.com/iyoubofficial-beep/ai-chat-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/iyoubofficial-beep/ai-chat-assistant/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

A clean, single-page chat interface backed by a streaming FastAPI service. Pick a model, send a message, and watch the reply arrive token by token — the same UX whether the tokens come from GPT-4o or Claude.

---

## Features

- **Live token streaming** — responses render incrementally via Server-Sent Events, with a blinking caret while the model is still typing.
- **Two providers, one interface** — switch between OpenAI and Anthropic Claude models from a dropdown; the frontend code never changes.
- **Clean provider abstraction** — a single `llm.py` module wraps both SDKs and exposes one `stream_chat` generator, so adding a third provider touches one file.
- **Multi-turn conversations** — full message history is sent on every turn for proper context.
- **Graceful failure** — missing API keys, backend-down, and provider errors surface as friendly in-UI messages rather than silent hangs.
- **Fully mocked test suite** — pytest runs green with **no real API keys**, so CI stays fast and free.

## Tech Stack

| Layer    | Technology                                                              |
| -------- | ----------------------------------------------------------------------- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript (strict), Tailwind CSS v4 |
| Backend  | Python 3.12, FastAPI, Uvicorn, Pydantic v2                              |
| AI SDKs  | `openai` + `anthropic` (async streaming clients)                       |
| Testing  | pytest + pytest-asyncio, with mocked provider clients                   |
| CI       | GitHub Actions (Python setup → install → pytest)                        |

## Getting Started

### Prerequisites

- **Node.js 20+** and **Python 3.11+**
- An API key for at least one provider:
  [OpenAI](https://platform.openai.com/api-keys) and/or
  [Anthropic](https://console.anthropic.com/settings/keys)

### 1. Backend (FastAPI)

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure your API keys
cp .env.example .env             # then edit .env and paste your real keys
export OPENAI_API_KEY="sk-..."        # or set via .env + a loader of your choice
export ANTHROPIC_API_KEY="sk-ant-..."

# Run the API (http://localhost:8000, docs at /docs)
uvicorn app.main:app --reload --port 8000
```

> You only need a key for the provider(s) you intend to use. The API exposes a
> `GET /health` endpoint that reports which providers are configured.

### 2. Frontend (Next.js)

```bash
cd frontend
npm install

# Optional: point at a non-default backend URL
cp .env.example .env.local       # defaults to http://localhost:8000

npm run dev                      # http://localhost:3000
```

Open **http://localhost:3000**, pick a model, and start chatting.

### Running the tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The suite mocks both AI SDKs, so it passes **without any API keys** — exactly what the CI workflow runs on every push.

## How It Works

```
Browser (Next.js)                 FastAPI backend                  Provider SDK
─────────────────                 ───────────────                  ────────────
 type a message  ──POST /chat──▶  validate (Pydantic)
                                  resolve model + provider
                                  stream_chat()  ───────────────▶  OpenAI / Anthropic
                                                                   (async streaming)
 render tokens  ◀──SSE: data:──   re-emit each text chunk  ◀──────  token deltas
   live, one                      as a JSON SSE frame
   at a time
                 ◀──data:[DONE]──  sentinel closes the stream
```

1. The UI sends the full conversation plus the chosen `provider` and `model` to `POST /chat`.
2. FastAPI validates the request with Pydantic and calls `stream_chat()`, which dispatches to the right provider wrapper in `llm.py`.
3. Each provider's **async streaming** API yields text deltas. The backend re-emits every chunk as a Server-Sent Event (`data: {"token": "..."}`), then closes with `data: [DONE]`.
4. The frontend reads the response body as a stream, parses each SSE frame, and appends tokens to the in-progress assistant message in real time.

Provider-specific code lives entirely in `backend/app/llm.py`; the endpoint, the models, and the entire frontend are provider-agnostic.

## Project Structure

```
ai-chat-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py      # FastAPI app, CORS, SSE /chat + /health endpoints
│   │   ├── llm.py       # OpenAI + Anthropic streaming wrappers (the only provider code)
│   │   └── models.py    # Pydantic request/response models
│   └── tests/           # pytest suite with mocked SDK clients
├── frontend/
│   └── src/
│       ├── app/         # App Router pages, layout, global styles
│       ├── components/  # MessageBubble
│       └── lib/         # SSE chat client + model catalog
└── .github/workflows/ci.yml
```

## Notes

This is a **portfolio demo** built to showcase clean full-stack architecture, real streaming, and a provider-agnostic AI integration. It is intentionally compact and not hardened for production (no auth, rate limiting, or persistence).

## License

[MIT](./LICENSE) © 2026 Ahmad Ayyoub
