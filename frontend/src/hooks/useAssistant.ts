"use client";

import { useCallback, useMemo } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { streamAssistantTurn, streamConversationTurn } from "@/lib/api/assistant";
import { listChatMessages } from "@/lib/api/chat";
import { listConversationMessages } from "@/lib/api/conversations";
import { queryKeys } from "@/lib/query-keys";
import { useAuth } from "@/lib/auth-context";
import { useShareToken } from "@/lib/share-token";
import type { AssistantEvent, AssistantUiContext } from "@/types/api";
import { useTurnStream } from "./useTurnStream";

/**
 * Conversation with the meeting assistant, streamed over Server-Sent Events.
 *
 * Without a ``conversationId`` it follows the latest conversation of the meeting (the original
 * behaviour); with one it reads and writes that conversation, which is how "New chat" and the
 * history list work. Proposals are persisted by the backend and read through ``useAgentActions``,
 * which is refreshed whenever a proposal event arrives.
 *
 * @param meetingId - Meeting identifier.
 * @param conversationId - Conversation to use, or null for the meeting's latest.
 * @returns History, the live turn, ``send`` (message and what the user was looking at) and ``stop``.
 */
export function useAssistant(meetingId: string, conversationId: string | null = null) {
  const queryClient = useQueryClient();
  const shareToken = useShareToken();
  const { user } = useAuth();
  const chatKey = conversationId
    ? queryKeys.conversationMessages(conversationId)
    : queryKeys.chat(meetingId, shareToken);

  const load = useMemo(
    () => () => (conversationId ? listConversationMessages(conversationId) : listChatMessages(meetingId)),
    [conversationId, meetingId]
  );

  const stream = useCallback(
    (
      message: string,
      onEvent: (event: AssistantEvent) => void,
      signal: AbortSignal,
      turnId: string,
      uiContext?: AssistantUiContext
    ) =>
      conversationId
        ? streamConversationTurn(conversationId, message, onEvent, signal, uiContext, turnId)
        : streamAssistantTurn(meetingId, message, onEvent, signal, uiContext, turnId),
    [conversationId, meetingId]
  );

  const onEvent = useCallback(
    (event: AssistantEvent): void => {
      if (event.type === "proposal") {
        void queryClient.invalidateQueries({ queryKey: queryKeys.agentActions(meetingId, shareToken) });
      }
      if (event.type === "tool_end" && (event.data.name === "create_artifact" || event.data.name === "export_minutes")) {
        void queryClient.invalidateQueries({ queryKey: queryKeys.artifacts(meetingId, shareToken) });
      }
    },
    [meetingId, queryClient, shareToken]
  );

  const refreshAfterTurn = useMemo(
    () => [queryKeys.agentActions(meetingId, shareToken), queryKeys.artifacts(meetingId, shareToken)],
    [meetingId, shareToken]
  );

  return useTurnStream<AssistantUiContext>({
    chatKey, load, stream, onEvent, refreshAfterTurn,
    pendingScope: user ? `assistant-retry:${user.id}:meeting:${meetingId}` : undefined,
    storageKey: user ? `assistant-retry:${user.id}:meeting:${meetingId}:${conversationId ?? "latest"}` : undefined,
  });
}
