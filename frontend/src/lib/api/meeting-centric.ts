import { fetchApi } from "./client";
import type { ActionItem, Meeting } from "@/types/api";

export interface Participant {
  id: string;
  user_id: string | null;
  email: string;
  display_name: string;
  role: "host" | "member" | "viewer";
  status: string;
  consent_at: string | null;
  online: boolean;
}
export interface RecordingTurn {
  id: string;
  recorder_user_id: string | null;
  label: string;
  audio_offset_start: number;
  audio_offset_end: number | null;
}
export interface AgendaLine {
  id: string;
  title: string;
  state: "next" | "now" | "done";
}
export interface RoomSnapshot {
  phase: string;
  ai_enabled: boolean;
  participants: Participant[];
  open_turn: RecordingTurn | null;
  turns: RecordingTurn[];
  pending_requests: { user_id: string }[];
  agenda: AgendaLine[];
  highlights: { id: string; segment_order: number }[];
  last_event_id: number;
}
export interface RoomMessage {
  kind: "user" | "ai";
  asked_by_name?: string | null;
  id: string;
  author_id: string | null;
  author_name: string | null;
  body: string;
  quote_text: string | null;
}
export interface RoomNote { content: string; version: number }
export interface AssignedTask extends ActionItem {
  meeting_title: string;
  project_name: string | null;
  assignee_name: string | null;
}
export interface SearchHit {
  result_id: string;
  meeting_id: string;
  meeting_title: string;
  text: string;
  start_time: number | null;
  project_name: string | null;
}
export interface SearchResponse {
  parsed: { terms: string[]; period: [string, string] | null; period_key: string | null; tags: string[]; people: string[]; project_labels: string[] };
  groups: Record<"meetings" | "moments" | "tasks", SearchHit[]>;
}
export interface CalendarState { google_calendar: { connected: boolean; account_email: string | null } }

/** Call a JSON API mutation with the shared authentication client. */
export function mutateJson<T>(path: string, method: string, body?: object): Promise<T> {
  return fetchApi<T>(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
}

/** Create a scheduled meeting or open a live room. */
export function createRoom(body: {
  title: string; start_now: boolean; scheduled_start?: string; project_id?: string;
  participants: { email: string; role: "member" }[]; tags: string[]; send_invites: boolean;
}): Promise<Meeting> {
  return mutateJson("/meetings", "POST", body);
}

/** Search the workspace using the requested retrieval mode. */
export function searchWorkspace(query: string, mode: "lexical" | "hybrid", signal: AbortSignal, scope = "all"): Promise<SearchResponse> {
  const params = new URLSearchParams({ q: query, mode, scope });
  return fetchApi(`/search?${params}`, { signal });
}
