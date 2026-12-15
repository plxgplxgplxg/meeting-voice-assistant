import type {
  AgentAction,
  ApproveActionInput,
  AssistantEvent,
  AssistantUiContext,
  ProposalPage,
} from "@/types/api";
import { flushSseBuffer, parseSseBuffer } from "../assistant-events";
import { fetchApi, fetchStream } from "./client";

/**
 * Send a message to the meeting assistant and stream its events.
 *
 * @param meetingId - Meeting identifier.
 * @param message - The user's message.
 * @param onEvent - Called for every event as it arrives.
 * @param signal - Aborts the stream, e.g. when the pane unmounts or the user presses Stop.
 * @param uiContext - What the user was looking at, so "this part" can be resolved.
 * @param turnId - Stable ID reused after a lost response.
 * @throws ApiError when the request is refused before streaming (quota, index not ready, ...).
 */
export async function streamAssistantTurn(
  meetingId: string,
  message: string,
  onEvent: (event: AssistantEvent) => void,
  signal?: AbortSignal,
  uiContext?: AssistantUiContext,
  turnId?: string
): Promise<void> {
  await streamTurnRequest(`/meetings/${meetingId}/assistant/turns`, message, onEvent, signal, uiContext, turnId);
}

/**
 * Send a message to one conversation and stream its events.
 *
 * Works for meeting and workspace conversations; workspace answers add ``card`` events.
 *
 * @param conversationId - Conversation identifier.
 * @param message - The user's message.
 * @param onEvent - Called for every event as it arrives.
 * @param signal - Aborts the stream.
 * @param uiContext - What the user was looking at (meeting conversations only).
 * @param turnId - Stable ID reused after a lost response.
 * @throws ApiError when the request is refused before streaming.
 */
export async function streamConversationTurn(
  conversationId: string,
  message: string,
  onEvent: (event: AssistantEvent) => void,
  signal?: AbortSignal,
  uiContext?: AssistantUiContext,
  turnId?: string,
  recipeId?: string,
): Promise<void> {
  await streamTurnRequest(
    `/assistant/conversations/${conversationId}/turns`,
    message,
    onEvent,
    signal,
    uiContext,
    turnId,
    recipeId
  );
}

async function streamTurnRequest(
  path: string,
  message: string,
  onEvent: (event: AssistantEvent) => void,
  signal?: AbortSignal,
  uiContext?: AssistantUiContext,
  turnId?: string,
  recipeId?: string,
): Promise<void> {
  const response = await fetchStream(path, {
    method: "POST",
    body: JSON.stringify({ message, ui_context: uiContext, turn_id: turnId, recipe_id: recipeId }),
    headers: { Accept: "text/event-stream" },
    signal,
  });
  if (!response.body) throw new Error("Chưa nhận được phản hồi của trợ lý.");

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let terminal = false;
  const relay = (event: AssistantEvent): void => {
    if (event.type === "done" || event.type === "error") terminal = true;
    onEvent(event);
  };
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parsed = parseSseBuffer(buffer);
    buffer = parsed.rest;
    parsed.events.forEach(relay);
  }
  flushSseBuffer(buffer + decoder.decode()).forEach(relay);
  if (!terminal) throw new Error("Kết nối bị gián đoạn. Thử lại để kiểm tra kết quả.");
}

/**
 * List the caller's own assistant proposals for a meeting.
 *
 * @param meetingId - Meeting identifier.
 * @param status - Optional status filter, e.g. ``proposed``.
 * @returns Proposals, newest first.
 */
export function listAgentActions(
  meetingId: string,
  status?: string
): Promise<AgentAction[]> {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return fetchApi<AgentAction[]>(`/meetings/${meetingId}/agent-actions${query}`);
}

/**
 * Apply a proposal, optionally with edited operations.
 *
 * @param meetingId - Meeting identifier.
 * @param actionId - Proposal identifier.
 * @param edits - Edited operations replacing the proposed ones.
 * @returns The applied proposal including the change set that can be reverted.
 */
export function approveAgentAction(
  meetingId: string,
  actionId: string,
  edits?: ApproveActionInput
): Promise<AgentAction> {
  return fetchApi<AgentAction>(
    `/meetings/${meetingId}/agent-actions/${actionId}:approve`,
    { method: "POST", body: JSON.stringify(edits ?? {}) }
  );
}

/**
 * Discard a proposal.
 *
 * @param meetingId - Meeting identifier.
 * @param actionId - Proposal identifier.
 * @returns The rejected proposal.
 */
export function rejectAgentAction(
  meetingId: string,
  actionId: string
): Promise<AgentAction> {
  return fetchApi<AgentAction>(
    `/meetings/${meetingId}/agent-actions/${actionId}:reject`,
    { method: "POST" }
  );
}

/**
 * One page of the before/after view of a transcript proposal (up to 50 segments per page).
 *
 * @param meetingId - Meeting identifier.
 * @param actionId - Proposal identifier.
 * @param page - Zero-based page number.
 * @returns The page with its changes, computed against the current transcript.
 */
export function getProposalPage(
  meetingId: string,
  actionId: string,
  page: number
): Promise<ProposalPage> {
  return fetchApi<ProposalPage>(`/meetings/${meetingId}/agent-actions/${actionId}/preview?page=${page}`);
}
