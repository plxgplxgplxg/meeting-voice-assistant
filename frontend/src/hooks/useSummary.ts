"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getSummary,
  listActionItems,
  regenerateSummary,
  updateActionItemStatus,
} from "@/lib/api/summary";
import type { ActionItemStatus } from "@/types/api";
import { queryKeys } from "@/lib/query-keys";
import { useShareToken } from "@/lib/share-token";

/**
 * Load the generated summary of a meeting.
 *
 * @param meetingId - Meeting identifier.
 * @returns Query resolving to the summary, or null when none exists yet.
 */
export function useSummary(meetingId: string) {
  const shareToken = useShareToken();

  return useQuery({
    queryKey: queryKeys.summary(meetingId, shareToken),
    queryFn: () => getSummary(meetingId),
  });
}

/**
 * Load the action items extracted from a meeting.
 *
 * @param meetingId - Meeting identifier.
 * @returns Query resolving to the action items.
 */
export function useActionItems(meetingId: string) {
  const shareToken = useShareToken();

  return useQuery({
    queryKey: queryKeys.actionItems(meetingId, shareToken),
    queryFn: () => listActionItems(meetingId),
  });
}

/**
 * Queue a new summary from the current transcript.
 *
 * The meeting is refetched so its ``summary_status`` turns ``pending``, which makes
 * the meeting query poll until the new summary is ready.
 *
 * @param meetingId - Meeting identifier.
 * @returns Mutation that requests regeneration.
 */
export function useRegenerateSummary(meetingId: string) {
  const queryClient = useQueryClient();
  const shareToken = useShareToken();

  return useMutation({
    mutationFn: () => regenerateSummary(meetingId),
    onSettled: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.meeting(meetingId, shareToken) }),
  });
}

/**
 * Mark an action item done or pending, then refetch the list.
 *
 * @param meetingId - Meeting identifier.
 * @returns Mutation taking the action item id and its new status.
 */
export function useUpdateActionItem(meetingId: string) {
  const queryClient = useQueryClient();
  const shareToken = useShareToken();

  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: ActionItemStatus }) =>
      updateActionItemStatus(meetingId, id, status),
    onSettled: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.actionItems(meetingId, shareToken) }),
  });
}
