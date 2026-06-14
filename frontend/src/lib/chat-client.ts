/** Thin client over the backend's POST /chat Server-Sent Events stream. */

import type { Provider } from "./models";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface StreamChatArgs {
  provider: Provider;
  model: string;
  messages: ChatMessage[];
  /** Called with each text token as it arrives. */
  onToken: (token: string) => void;
  /** Abort the in-flight request (e.g. on unmount or a new send). */
  signal?: AbortSignal;
}

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

/** A backend error frame arrived instead of (or before) tokens. */
export class ChatStreamError extends Error {}

/**
 * Stream a chat completion. Resolves once the server sends `[DONE]`.
 * Tokens are delivered incrementally via `onToken`.
 */
export async function streamChat({
  provider,
  model,
  messages,
  onToken,
  signal,
}: StreamChatArgs): Promise<void> {
  const response = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider, model, messages }),
    signal,
  });

  if (!response.ok || !response.body) {
    throw new ChatStreamError(
      `Backend responded ${response.status} ${response.statusText}`,
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // SSE frames are separated by a blank line.
    let separator = buffer.indexOf("\n\n");
    while (separator !== -1) {
      const frame = buffer.slice(0, separator);
      buffer = buffer.slice(separator + 2);
      handleFrame(frame, onToken);
      separator = buffer.indexOf("\n\n");
    }
  }
}

function handleFrame(frame: string, onToken: (token: string) => void): void {
  const line = frame
    .split("\n")
    .find((l) => l.startsWith("data: "));
  if (!line) return;

  const payload = line.slice("data: ".length);
  if (payload === "[DONE]") return;

  let data: { token?: string; error?: string };
  try {
    data = JSON.parse(payload);
  } catch {
    return; // ignore malformed frame
  }

  if (data.error) {
    throw new ChatStreamError(data.error);
  }
  if (typeof data.token === "string") {
    onToken(data.token);
  }
}
