"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { listDeletedMeetings, purgeMeetings, restoreMeetings, trashMeetings } from "@/lib/api/meetings";
import { useAuth } from "@/lib/auth-context";
import { queryKeys } from "@/lib/query-keys";

function useRefreshMeetings(): () => Promise<void> {
  const queryClient = useQueryClient();
  return async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: queryKeys.meetings }),
      queryClient.invalidateQueries({ queryKey: ["project"] }),
      queryClient.invalidateQueries({ queryKey: ["projects"] }),
    ]);
  };
}

/**
 * Move meetings to the trash and undo that by restoring them.
 *
 * @returns Mutations that take a list of meeting identifiers.
 */
export function useTrashMeetings() {
  const refresh = useRefreshMeetings();
  return {
    trash: useMutation({ mutationFn: trashMeetings, onSuccess: refresh }),
    restore: useMutation({ mutationFn: restoreMeetings, onSuccess: refresh }),
  };
}

/**
 * The trash of meetings with restore and permanent delete.
 *
 * @returns The trash query and mutations that take a list of meeting identifiers.
 */
export function useMeetingTrash() {
  const { user } = useAuth();
  const refresh = useRefreshMeetings();
  return {
    trash: useQuery({
      queryKey: queryKeys.deletedMeetings,
      queryFn: listDeletedMeetings,
      enabled: user !== null,
      staleTime: 0,
    }),
    restore: useMutation({ mutationFn: restoreMeetings, onSuccess: refresh }),
    purge: useMutation({ mutationFn: purgeMeetings, onSuccess: refresh }),
  };
}
