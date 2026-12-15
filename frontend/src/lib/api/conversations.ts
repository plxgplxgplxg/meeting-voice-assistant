import type { ChatMessage, Conversation, ConversationScope } from "@/types/api";
import { fetchApi } from "./client";

/** Filters of the conversation history list. */
export interface ConversationFilter {
  scope?: ConversationScope;
  meetingId?: string;
  query?: string;
  limit?: number;
}

/**
 * List the caller's conversations that hold messages, most recently active first.
 *
 * @param filter - Optional scope, meeting and title search.
 * @returns Conversations for the history list.
 */
export function listConversations(filter: ConversationFilter = {}): Promise<Conversation[]> {
  const params = new URLSearchParams();
  if (filter.scope) params.set("scope", filter.scope);
  if (filter.meetingId) params.set("meeting_id", filter.meetingId);
  if (filter.query?.trim()) params.set("q", filter.query.trim());
  if (filter.limit) params.set("limit", String(filter.limit));
  const query = params.toString();
  return fetchApi<Conversation[]>(`/assistant/conversations${query ? `?${query}` : ""}`);
}

/**
 * Open a new empty conversation (New chat).
 *
 * @param input - ``meeting`` scope needs a meeting; ``workspace`` may carry a project filter.
 * @returns The new conversation.
 */
export function createConversation(input: {
  scope: ConversationScope;
  meetingId?: string;
  projectId?: string;
  meetingIds?: string[];
}): Promise<Conversation> {
  return fetchApi<Conversation>("/assistant/conversations", {
    method: "POST",
    body: JSON.stringify({
      scope: input.scope,
      meeting_id: input.meetingId ?? null,
      project_id: input.projectId ?? null,
      meeting_ids: input.meetingIds ?? null,
    }),
  });
}

/**
 * Load the selected conversation's current scope.
 * @param conversationId - Conversation identifier.
 * @returns The conversation and its available project name.
 */
export function getConversation(conversationId: string): Promise<Conversation> {
  return fetchApi<Conversation>(`/assistant/conversations/${conversationId}`);
}

/**
 * Rename a conversation.
 *
 * @param conversationId - Conversation identifier.
 * @param title - New title.
 * @returns The updated conversation.
 */
export function renameConversation(conversationId: string, title: string): Promise<Conversation> {
  return fetchApi<Conversation>(`/assistant/conversations/${conversationId}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });
}

/**
 * Hide a conversation from the history.
 *
 * @param conversationId - Conversation identifier.
 */
export async function deleteConversation(conversationId: string): Promise<void> {
  await fetchApi(`/assistant/conversations/${conversationId}`, { method: "DELETE" });
}

/**
 * Messages of one conversation, oldest first.
 *
 * @param conversationId - Conversation identifier.
 * @returns The messages, with the cards stored in ``blocks``.
 */
export function listConversationMessages(conversationId: string): Promise<ChatMessage[]> {
  return fetchApi<ChatMessage[]>(`/assistant/conversations/${conversationId}/messages`);
}
