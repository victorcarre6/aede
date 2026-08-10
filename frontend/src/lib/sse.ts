/** Server-Sent Events wrapper with auto-reconnect. Pure — no React. */

import type { SSEEvent } from "./types";

export type ConnState = "connecting" | "open" | "closed";

interface Handlers {
  onEvent: (event: SSEEvent) => void;
  onState?: (state: ConnState) => void;
}

/**
 * Subscribe to `/api/events`. Returns a disposer that permanently closes the
 * stream. The browser's EventSource already reconnects on transient drops; we
 * surface the connection state for the UI.
 */
export function connectEvents({ onEvent, onState }: Handlers): () => void {
  let source: EventSource | null = null;
  let closed = false;

  const open = () => {
    if (closed) return;
    onState?.("connecting");
    source = new EventSource("/api/events");

    source.onopen = () => onState?.("open");

    source.onmessage = (msg) => {
      try {
        onEvent(JSON.parse(msg.data) as SSEEvent);
      } catch {
        /* ignore malformed frames */
      }
    };

    source.onerror = () => {
      onState?.("connecting");
      // EventSource retries automatically; nothing else to do.
    };
  };

  open();

  return () => {
    closed = true;
    source?.close();
    onState?.("closed");
  };
}
