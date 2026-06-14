import type { ChatMessage } from "@/lib/chat-client";

interface MessageBubbleProps {
  message: ChatMessage;
  /** True while this assistant message is still streaming. */
  streaming?: boolean;
}

export function MessageBubble({ message, streaming }: MessageBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={[
          "max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap break-words",
          isUser
            ? "bg-accent text-white rounded-br-sm"
            : "bg-surface-2 text-slate-100 border border-border-subtle rounded-bl-sm",
          streaming ? "streaming-caret" : "",
        ].join(" ")}
      >
        {message.content}
      </div>
    </div>
  );
}
