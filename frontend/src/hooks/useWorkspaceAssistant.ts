"use client";

import { useCallback, useMemo } from "react";
import { streamConversationTurn } from "@/lib/api/assistant";
import { listConversationMessages } from "@/lib/api/conversations";
import { useAuth } from "@/lib/auth-context";
import { queryKeys } from "@/lib/query-keys";
import type { AssistantEvent } from "@/types/api";
import { useTurnStream } from "./useTurnStream";

/**
 * Conversation with the workspace assistant, which answers across every recording of the user.
 *
 * @param conversationId - The workspace conversation, or null before one exists.
 * @returns History, the live turn (with cards), ``send`` and ``stop``.
 */
export function useWorkspaceAssistant(conversationId: string | null) {
  const { user } = useAuth();
  const chatKey = queryKeys.conversationMessages(conversationId ?? "none");
  const load = useMemo(
    () => (conversationId ? () => listConversationMessages(conversationId) : null),
    [conversationId]
  );
  const stream = useCallback(
    (message: string, onEvent: (event: AssistantEvent) => void, signal: AbortSignal, turnId: string, recipe?: string): Promise<void> => {
      if (!conversationId) return Promise.resolve();
      return streamConversationTurn(conversationId, message, onEvent, signal, undefined, turnId, recipe);
    },
    [conversationId]
  );
  return useTurnStream({
    chatKey, load, stream,
    pendingScope: user ? `assistant-retry:${user.id}:workspace` : undefined,
    storageKey: user && conversationId ? `assistant-retry:${user.id}:workspace:${conversationId}` : undefined,
  });
}
