import type { AssistantCard, Citation } from "../types/api";

/** Where inside a meeting a link should land. */
export interface MeetingTarget {
  /** Transcript segment to highlight. */
  segmentId?: string | null;
  /** Second of the recording to seek to. */
  time?: number | null;
  /** Action item to highlight in the tasks tab. */
  taskId?: string | null;
}

/**
 * Build the URL of a meeting page, optionally pointing at one place inside it.
 *
 * @param meetingId - Meeting identifier.
 * @param target - Segment, time or task to open.
 * @returns A same-origin path with the target in the query string.
 */
export function meetingHref(meetingId: string, target: MeetingTarget = {}): string {
  const params = new URLSearchParams();
  if (target.segmentId) params.set("segment", target.segmentId);
  if (target.time !== null && target.time !== undefined && Number.isFinite(target.time)) {
    params.set("t", String(Math.max(0, Math.floor(target.time))));
  }
  if (target.taskId) params.set("task", target.taskId);
  const query = params.toString();
  return `/meetings/${meetingId}${query ? `?${query}` : ""}`;
}

/**
 * Link of a card the assistant produced.
 *
 * @param card - Meeting or task card.
 * @returns The meeting page; a task card also highlights its task.
 */
export function cardHref(card: AssistantCard): string {
  return card.type === "task"
    ? meetingHref(card.meeting_id, { taskId: card.task_id })
    : card.is_deleted ? "/trash" : meetingHref(card.meeting_id);
}

/**
 * Link of a citation that points into another meeting.
 *
 * @param citation - Citation carrying a ``meeting_id``.
 * @returns The meeting page at the cited second, or null for a citation of the open meeting.
 */
export function citationHref(citation: Citation): string | null {
  if (!citation.meeting_id) return null;
  return meetingHref(citation.meeting_id, { segmentId: citation.segment_id, time: citation.start_time });
}

/** The target encoded in a meeting page's query string, or an empty target. */
export function parseMeetingTarget(search: URLSearchParams): MeetingTarget {
  const time = Number(search.get("t"));
  return {
    segmentId: search.get("segment"),
    time: search.get("t") !== null && Number.isFinite(time) && time >= 0 ? time : null,
    taskId: search.get("task"),
  };
}

const CARD_LABEL = /\[([MT]\d+)\]/g;

/**
 * Labels of the cards an answer mentions, in order of first appearance.
 *
 * @param text - Answer text containing markers such as ``[M1]`` or ``[T3]``.
 * @returns Unique labels.
 */
export function cardLabelsIn(text: string): string[] {
  return Array.from(new Set(Array.from(text.matchAll(CARD_LABEL), (match) => match[1])));
}
