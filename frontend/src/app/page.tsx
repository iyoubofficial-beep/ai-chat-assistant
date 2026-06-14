"use client";

import { useEffect, useRef, useState } from "react";

import { MessageBubble } from "@/components/MessageBubble";
import {
  ChatStreamError,
  streamChat,
  type ChatMessage,
} from "@/lib/chat-client";
import {
  DEFAULT_MODEL,
  MODEL_OPTIONS,
  modelKey,
  type ModelOption,
} from "@/lib/models";

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [selected, setSelected] = useState<ModelOption>(DEFAULT_MODEL);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const scrollRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  // Auto-scroll to the newest message as content streams in.
  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages]);

  // Cancel any in-flight stream when the page unmounts.
  useEffect(() => () => abortRef.current?.abort(), []);

  async function handleSend() {
    const text = input.trim();
    if (!text || isStreaming) return;

    setError(null);
    setInput("");

    const userMessage: ChatMessage = { role: "user", content: text };
    const history = [...messages, userMessage];
    // Push the user turn plus an empty assistant turn we'll stream into.
    setMessages([...history, { role: "assistant", content: "" }]);
    setIsStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChat({
        provider: selected.provider,
        model: selected.model,
        messages: history,
        signal: controller.signal,
        onToken: (token) => {
          setMessages((prev) => {
            const next = [...prev];
            const last = next[next.length - 1];
            next[next.length - 1] = {
              ...last,
              content: last.content + token,
            };
            return next;
          });
        },
      });
    } catch (err) {
      if (controller.signal.aborted) return;
      const message =
        err instanceof ChatStreamError
          ? err.message
          : "Could not reach the backend. Is it running on port 8000?";
      setError(message);
      // Drop the empty assistant placeholder on failure.
      setMessages((prev) => {
        const last = prev[prev.length - 1];
        if (last?.role === "assistant" && last.content === "") {
          return prev.slice(0, -1);
        }
        return prev;
      });
    } finally {
      setIsStreaming(false);
      abortRef.current = null;
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void handleSend();
    }
  }

  const isEmpty = messages.length === 0;

  return (
    <main className="mx-auto flex h-dvh max-w-3xl flex-col px-4">
      <header className="flex items-center justify-between gap-4 border-b border-border-subtle py-4">
        <div>
          <h1 className="text-lg font-semibold tracking-tight">
            AI Chat Assistant
          </h1>
          <p className="text-xs text-slate-400">
            Streaming across OpenAI &amp; Anthropic Claude
          </p>
        </div>
        <label className="flex flex-col items-end gap-1">
          <span className="text-[10px] uppercase tracking-wider text-slate-500">
            Model
          </span>
          <select
            value={modelKey(selected)}
            onChange={(e) => {
              const next = MODEL_OPTIONS.find(
                (o) => modelKey(o) === e.target.value,
              );
              if (next) setSelected(next);
            }}
            disabled={isStreaming}
            className="rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-sm text-slate-100 outline-none focus:border-accent disabled:opacity-60"
          >
            {MODEL_OPTIONS.map((option) => (
              <option key={modelKey(option)} value={modelKey(option)}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
      </header>

      <div
        ref={scrollRef}
        className="flex flex-1 flex-col gap-3 overflow-y-auto py-6"
      >
        {isEmpty ? (
          <div className="m-auto max-w-sm text-center text-slate-400">
            <p className="text-base font-medium text-slate-300">
              Start a conversation
            </p>
            <p className="mt-1 text-sm">
              Ask anything. Switch models from the dropdown — replies stream in
              token by token.
            </p>
          </div>
        ) : (
          messages.map((message, i) => (
            <MessageBubble
              key={i}
              message={message}
              streaming={
                isStreaming &&
                i === messages.length - 1 &&
                message.role === "assistant"
              }
            />
          ))
        )}
      </div>

      {error && (
        <div className="mb-3 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="mb-6 flex items-end gap-2 rounded-2xl border border-border-subtle bg-surface p-2">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={1}
          placeholder="Send a message…"
          className="max-h-40 flex-1 resize-none bg-transparent px-2 py-1.5 text-sm text-slate-100 outline-none placeholder:text-slate-500"
        />
        <button
          onClick={() => void handleSend()}
          disabled={isStreaming || input.trim().length === 0}
          className="rounded-xl bg-accent px-4 py-2 text-sm font-medium text-white transition hover:bg-accent-soft disabled:cursor-not-allowed disabled:opacity-40"
        >
          {isStreaming ? "…" : "Send"}
        </button>
      </div>
    </main>
  );
}
