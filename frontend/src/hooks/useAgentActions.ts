"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  approveAgentAction,
  listAgentActions,
  rejectAgentAction,
} from "@/lib/api/assistant";
import { isApiError } from "@/lib/api/client";
import { queryKeys } from "@/lib/query-keys";
import { useShareToken } from "@/lib/share-token";
import type { AgentAction, ApproveActionInput } from "@/types/api";

const EMPTY_ACTIONS: AgentAction[] = [];

interface ApproveInput {
  actionId: string;
  edits?: ApproveActionInput;
}

/**
 * The caller's pending assistant proposals and the decisions on them.
 *
 * Approving applies the change through the same command layer as manual edits, so
 * the transcript, summary state, action items, history and meeting are refetched
 * afterwards. A stale or expired proposal fails with a 409 the card can show.
 *
 * @param meetingId - Meeting identifier.
 * @param enabled - Load proposals only for signed-in users (guests have none).
 * @returns Pending proposals, the most recently applied one and the approve and reject mutations.
 */
export function useAgentActions(meetingId: string, enabled = true) {
  const queryClient = useQueryClient();
  const shareToken = useShareToken();
  const actionsKey = queryKeys.agentActions(meetingId, shareToken);

  const pending = useQuery({
    queryKey: actionsKey,
    queryFn: () => listAgentActions(meetingId, "proposed"),
    enabled,
  });

  const applied = useQuery({
    queryKey: [...actionsKey, "applied"],
    queryFn: () => listAgentActions(meetingId, "applied"),
    enabled,
  });

  const refreshMeetingData = (): Promise<unknown[]> =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: actionsKey }),
      queryClient.invalidateQueries({ queryKey: [...actionsKey, "applied"] }),
      queryClient.invalidateQueries({ queryKey: queryKeys.transcript(meetingId, shareToken) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.summary(meetingId, shareToken) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.actionItems(meetingId, shareToken) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.meeting(meetingId, shareToken) }),
      queryClient.invalidateQueries({ queryKey: queryKeys.changeSets(meetingId, shareToken) }),
    ]);

  const approve = useMutation({
    mutationFn: async ({ actionId, edits }: ApproveInput): Promise<AgentAction> => {
      try {
        return await approveAgentAction(meetingId, actionId, edits);
      } catch (error) {
        if (isApiError(error) && error.status !== 0 && error.status < 500 && error.code !== "ALREADY_DECIDED") {
          throw error;
        }
        const saved = await listAgentActions(meetingId, "applied");
        const appliedAction = saved.find((action) => action.id === actionId);
        if (appliedAction) return appliedAction;
        throw error;
      }
    },
    onSettled: refreshMeetingData,
  });

  const reject = useMutation({
    mutationFn: (actionId: string) => rejectAgentAction(meetingId, actionId),
    onSettled: () => queryClient.invalidateQueries({ queryKey: actionsKey }),
  });

  const latestApplied = applied.data?.[0] ?? null;

  return {
    proposals: pending.data ?? EMPTY_ACTIONS,
    latestApplied,
    isLoading: pending.isLoading,
    approve,
    reject,
  };
}
