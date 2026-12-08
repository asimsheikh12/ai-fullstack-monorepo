import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

export type ChatRequest = components["schemas"]["ChatRequest"];
export type ChatResponse = components["schemas"]["ChatResponse"];
export type DocumentIn = components["schemas"]["DocumentIn"];

/** Typed REST client generated from the FastAPI OpenAPI schema. */
export function createApiClient(baseUrl: string) {
  return createClient<paths>({ baseUrl });
}

type Schemas = components["schemas"];

/** One SSE event from /chat/stream: `type` is the `event:` line, the rest is its `data:` JSON. */
export type StreamEvent =
  | ({ type: "token" } & Schemas["TokenEvent"])
  | ({ type: "tool" } & Schemas["ToolEvent"])
  | ({ type: "done" } & Schemas["DoneEvent"])
  | ({ type: "error" } & Schemas["ErrorEvent"]);

/** Stream a chat turn from POST /api/v1/chat/stream (Server-Sent Events). */
export async function* streamChat(
  baseUrl: string,
  body: { message: string; thread_id?: string },
  signal?: AbortSignal,
): AsyncGenerator<StreamEvent> {
  const res = await fetch(`${baseUrl}/api/v1/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) throw new Error(`Chat request failed: ${res.status}`);

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      const event = /^event: (.+)$/m.exec(frame)?.[1];
      const data = /^data: (.+)$/m.exec(frame)?.[1];
      if (event && data) yield { type: event, ...JSON.parse(data) } as StreamEvent;
    }
  }
}
