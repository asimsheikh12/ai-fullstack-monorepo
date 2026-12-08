"use client";

import { useState } from "react";
import { useChat } from "./use-chat";

export function Chat() {
  const { messages, pending, error, send, stop, reset } = useChat();
  const [input, setInput] = useState("");

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || pending) return;
    setInput("");
    void send(text);
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      <header className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">Chat</h1>
        <button onClick={reset} className="text-sm text-neutral-500 hover:underline">
          New chat
        </button>
      </header>

      <ul className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto">
        {messages.map((m) => (
          <li
            key={m.id}
            className={
              m.role === "user"
                ? "self-end rounded-lg bg-neutral-900 px-3 py-2 text-white dark:bg-neutral-100 dark:text-neutral-900"
                : "self-start rounded-lg bg-neutral-100 px-3 py-2 dark:bg-neutral-800"
            }
          >
            {m.tools && m.tools.length > 0 && (
              <p className="mb-1 text-xs text-neutral-500">Used: {m.tools.join(", ")}</p>
            )}
            <p className="whitespace-pre-wrap">{m.content || (pending ? "…" : "")}</p>
          </li>
        ))}
      </ul>

      {error && <p className="text-sm text-red-600">{error}</p>}

      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask something…"
          className="flex-1 rounded-md border border-neutral-300 bg-transparent px-3 py-2 dark:border-neutral-700"
        />
        {pending ? (
          <button type="button" onClick={stop} className="rounded-md border px-4 py-2">
            Stop
          </button>
        ) : (
          <button type="submit" className="rounded-md bg-neutral-900 px-4 py-2 text-white dark:bg-white dark:text-neutral-900">
            Send
          </button>
        )}
      </form>
    </div>
  );
}
