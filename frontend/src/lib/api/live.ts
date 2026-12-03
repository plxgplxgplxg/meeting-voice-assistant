import type { DraftSegment, LiveFinalizeResult, LiveSession } from "@/types/api";
import { fetchApi } from "./client";

/**
 * Create a meeting in the recording state and its live session.
 *
 * @param title - Optional meeting title.
 * @returns The new session; connect the WebSocket of its meeting to stream audio.
 */
export function startLiveSession(title: string): Promise<LiveSession> {
  return fetchApi<LiveSession>("/live/sessions", {
    method: "POST",
    body: JSON.stringify({ title: title.trim() || null }),
  });
}

/**
 * Recordings of the signed-in user that can still be continued or finished.
 *
 * @returns Open sessions, newest first.
 */
export function listOpenLiveSessions(): Promise<LiveSession[]> {
  return fetchApi<LiveSession[]>("/live/sessions");
}

/**
 * Finish a recording: the server joins the stored audio and starts official processing.
 *
 * @param meetingId - Meeting being recorded.
 * @returns The result; ``discarded`` is true when there was no audio.
 */
export function finalizeLiveSession(meetingId: string): Promise<LiveFinalizeResult> {
  return fetchApi<LiveFinalizeResult>(`/meetings/${meetingId}/live:finalize`, { method: "POST" });
}

/**
 * The draft transcript recognised so far.
 *
 * @param meetingId - Meeting identifier.
 * @returns Draft segments in order.
 */
export function getDraftTranscript(meetingId: string): Promise<DraftSegment[]> {
  return fetchApi<DraftSegment[]>(`/meetings/${meetingId}/draft-transcript`);
}
