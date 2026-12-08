"use client";

import { streamChat } from "@repo/api-client";
import { useCallback, useRef, useState } from "react";
import { API_URL } from "@/lib/config";

export type Message = { id: string; role: "user" | "assistant"; content: string; tools?: string[] };

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const threadId = useRef<string>(crypto.randomUUID());
  const abort = useRef<AbortController | null>(null);

  const send = useCallback(async (text: string) => {
    const assistantId = crypto.randomUUID();
    setError(null);
    setPending(true);
    setMessages((m) => [
      ...m,
      { id: crypto.randomUUID(), role: "user", content: text },
      { id: assistantId, role: "assistant", content: "", tools: [] },
    ]);

    const update = (fn: (msg: Message) => Message) =>
      setMessages((m) => m.map((msg) => (msg.id === assistantId ? fn(msg) : msg)));

    abort.current = new AbortController();
    try {
      for await (const ev of streamChat(
        API_URL,
        { message: text, thread_id: threadId.current },
        abort.current.signal,
      )) {
        if (ev.type === "token") update((m) => ({ ...m, content: m.content + ev.text }));
        if (ev.type === "tool") update((m) => ({ ...m, tools: [...(m.tools ?? []), ev.name] }));
        if (ev.type === "error") setError(ev.message);
      }
    } catch (e) {
      if ((e as Error).name !== "AbortError") setError((e as Error).message);
    } finally {
      setPending(false);
    }
  }, []);

  const stop = useCallback(() => abort.current?.abort(), []);
  const reset = useCallback(() => {
    abort.current?.abort();
    threadId.current = crypto.randomUUID();
    setMessages([]);
    setError(null);
  }, []);

  return { messages, pending, error, send, stop, reset };
}
