"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createConversation,
  deleteConversation,
  listConversations,
  renameConversation,
} from "@/lib/api/conversations";
import { queryKeys } from "@/lib/query-keys";
import type { Conversation, ConversationScope } from "@/types/api";

const EMPTY: Conversation[] = [];

/**
 * History of assistant conversations of one scope, with New chat, rename and delete.
 *
 * @param scope - ``meeting`` (pass ``meetingId``) or ``workspace``.
 * @param meetingId - Meeting whose conversations to list, for the ``meeting`` scope.
 * @param enabled - Set to false to skip loading, e.g. while the history list is closed.
 * @returns The conversations and the mutations.
 */
export function useConversations(scope: ConversationScope, meetingId: string | null = null, enabled = true) {
  const queryClient = useQueryClient();
  const key = queryKeys.conversations(scope, meetingId);
  const refresh = () => queryClient.invalidateQueries({ queryKey: queryKeys.conversationsAll });

  const list = useQuery({
    queryKey: key,
    queryFn: () => listConversations({ scope, meetingId: meetingId ?? undefined, limit: 30 }),
    enabled,
  });

  const create = useMutation({
    mutationFn: (input?: string | { meetingIds: string[] }) =>
      typeof input === "object"
        ? createConversation({ scope: "meeting_set", meetingIds: input.meetingIds })
        : createConversation({ scope, meetingId: meetingId ?? undefined, projectId: input }),
    onSuccess: refresh,
  });
  const rename = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) => renameConversation(id, title),
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: (id: string) => deleteConversation(id),
    onSuccess: refresh,
  });

  return { conversations: list.data ?? EMPTY, isLoading: list.isLoading, create, rename, remove };
}
