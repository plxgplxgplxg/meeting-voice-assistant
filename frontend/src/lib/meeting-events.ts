export interface EventFrame {
  id: string | null;
  event: string;
  data: unknown;
}

export interface StreamSegment {
  id: string;
  order: number;
  start: number;
  end: number;
  text: string;
  speaker: string | null;
}

export interface SegmentBatchItem {
  id: string;
  sequence_order: number;
  start_time: number;
  end_time: number;
  content: string;
  speaker_label?: string;
}

const FRAME_SEPARATOR = "\n\n";

/**
 * Split buffered Server-Sent Events text into complete frames, keeping each frame's ``id``.
 *
 * @param buffer - Text received so far, possibly ending in a partial frame.
 * @returns The decoded frames and the unfinished remainder. Comment frames and malformed JSON are skipped.
 */
export function parseEventFrames(buffer: string): { frames: EventFrame[]; rest: string } {
  const parts = buffer.split(FRAME_SEPARATOR);
  const rest = parts.pop() ?? "";
  const frames: EventFrame[] = [];
  for (const part of parts) {
    const lines = part.split("\n");
    const event = lines.find((line) => line.startsWith("event:"))?.slice(6).trim();
    const data = lines.find((line) => line.startsWith("data:"))?.slice(5).trim();
    const id = lines.find((line) => line.startsWith("id:"))?.slice(3).trim() ?? null;
    if (!event || data === undefined) continue;
    try {
      frames.push({ id, event, data: JSON.parse(data) });
    } catch {
      // A malformed frame must not break the stream.
    }
  }
  return { frames, rest };
}

/**
 * Reconnect delay with exponential backoff, capped at 30 seconds.
 *
 * @param failures - Consecutive failed attempts so far (1 for the first retry).
 * @returns Milliseconds to wait.
 */
export function backoffDelay(failures: number): number {
  return Math.min(30000, 1000 * 2 ** Math.max(0, failures - 1));
}

/**
 * Add a batch of streamed segments to what is already known, ignoring segments seen before.
 *
 * @param current - Segments received so far, ordered by sequence number.
 * @param items - Items of one ``segment`` event.
 * @returns A new array in sequence order without duplicates.
 */
export function mergeSegments(current: StreamSegment[], items: SegmentBatchItem[]): StreamSegment[] {
  const seen = new Set(current.map((segment) => segment.order));
  const added = items
    .filter((item) => !seen.has(item.sequence_order))
    .map((item) => ({
      id: item.id,
      order: item.sequence_order,
      start: item.start_time,
      end: item.end_time,
      text: item.content,
      speaker: item.speaker_label ?? null,
    }));
  return added.length === 0 ? current : [...current, ...added].sort((a, b) => a.order - b.order);
}
