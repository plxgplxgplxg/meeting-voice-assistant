import { fetchStream, isApiError } from "./api/client.ts";
import { backoffDelay, parseEventFrames, type EventFrame } from "./meeting-events.ts";

const RETRYABLE_CLIENT_ERRORS = new Set([408, 425, 429]);

export interface EventStreamOptions {
  /** Backend path of the stream, for example ``/meetings/{id}/events``. */
  path: string;
  signal: AbortSignal;
  /** Handle one frame; return true to end the stream for good (for example after ``gone``). */
  onFrame: (frame: EventFrame) => boolean | void;
  /** Value for ``Last-Event-ID`` when reconnecting, or null for a fresh start. */
  getLastEventId?: () => string | null;
  onConnectionChange?: (connected: boolean) => void;
}

function wait(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const timer = setTimeout(resolve, ms);
    signal.addEventListener("abort", () => {
      clearTimeout(timer);
      resolve();
    }, { once: true });
  });
}

async function consume(response: Response, onFrame: EventStreamOptions["onFrame"]): Promise<boolean> {
  if (!response.body) return false;
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return false;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    const parsed = parseEventFrames(buffer);
    buffer = parsed.rest;
    for (const frame of parsed.frames) {
      if (onFrame(frame) === true) return true;
    }
  }
}

/**
 * Follow a Server-Sent Events endpoint with authentication, reconnecting with backoff.
 *
 * ``EventSource`` cannot send the ``Authorization`` header, so the stream is read with ``fetch``.
 * It resumes after the last event id, retries network errors and server errors, and gives up on
 * client errors other than the retryable ones (408, 425, 429).
 *
 * @param options - Path, abort signal and callbacks.
 * @returns Resolves when the signal aborts, a frame handler ends the stream, or a permanent error occurs.
 */
export async function followEventStream(options: EventStreamOptions): Promise<void> {
  const { path, signal, onFrame, getLastEventId, onConnectionChange } = options;
  let failures = 0;
  while (!signal.aborted) {
    try {
      const headers: Record<string, string> = { Accept: "text/event-stream" };
      const lastEventId = getLastEventId?.() ?? null;
      if (lastEventId) headers["Last-Event-ID"] = lastEventId;
      const response = await fetchStream(path, { signal, headers });
      failures = 0;
      onConnectionChange?.(true);
      if (await consume(response, onFrame)) {
        onConnectionChange?.(false);
        return;
      }
    } catch (error: unknown) {
      if (signal.aborted) return;
      const permanent =
        isApiError(error) && error.status >= 400 && error.status < 500 && !RETRYABLE_CLIENT_ERRORS.has(error.status);
      if (permanent) break;
      failures += 1;
    }
    onConnectionChange?.(false);
    if (failures === 0) failures = 1;
    await wait(backoffDelay(failures), signal);
  }
  onConnectionChange?.(false);
}
