"use client";

import { useEffect, useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createShareLink, getMeeting, reprocessMeeting } from "@/lib/api/meetings";
import { MeetingStatus, isProcessingStatus } from "@/lib/meeting-status";
import { queryKeys } from "@/lib/query-keys";
import { useShareToken } from "@/lib/share-token";
import type { Meeting, SharePermission } from "@/types/api";

export const MEETING_POLL_INTERVAL_MS = 4000;
export const MEETING_STREAMED_POLL_INTERVAL_MS = 30000;

/**
 * Whether a meeting still changes on the server, so a client should follow it.
 *
 * @param meeting - The meeting as last loaded.
 * @returns True while it is being recorded or processed, or its summary or index is being built.
 */
export function isMeetingActive(meeting: Pick<Meeting, "status" | "summary_status" | "index_status">): boolean {
  return (
    meeting.status === "recording" ||
    isProcessingStatus(meeting.status) ||
    meeting.summary_status === "pending" ||
    meeting.index_status === "pending"
  );
}

/**
 * Load a meeting and keep it fresh while the backend is processing it.
 *
 * Polls every 4 seconds while the meeting is recording, processing or rebuilding its summary or
 * index, and stops on `ready` or `failed`. While an event stream delivers the changes the poll
 * slows to a 30 second safety net. When the status or
 * the summary state changes, the transcript, summary, action items and audio URL are
 * refetched, and once the meeting is ready the quota usage is refreshed too.
 *
 * @param meetingId - Meeting identifier.
 * @param streamOpen - True while a Server-Sent Events stream is connected for this meeting.
 * @returns The meeting query.
 */
export function useMeeting(meetingId: string, streamOpen: boolean = false) {
  const shareToken = useShareToken();
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: queryKeys.meeting(meetingId, shareToken),
    queryFn: () => getMeeting(meetingId),
    refetchInterval: (current) => {
      const meeting = current.state.data;
      if (!meeting || !isMeetingActive(meeting)) return false;
      return streamOpen ? MEETING_STREAMED_POLL_INTERVAL_MS : MEETING_POLL_INTERVAL_MS;
    },
  });

  const status = query.data?.status;
  const summaryStatus = query.data?.summary_status;
  const lastSeen = useRef<{
    id: string;
    status: MeetingStatus;
    summaryStatus: string | undefined;
  } | null>(null);

  useEffect(() => {
    if (!status) return;
    const previous = lastSeen.current;
    const changed =
      previous &&
      previous.id === meetingId &&
      (previous.status !== status || previous.summaryStatus !== summaryStatus);
    if (changed) {
      const dependentKeys = [
        queryKeys.transcript(meetingId, shareToken),
        queryKeys.summary(meetingId, shareToken),
        queryKeys.actionItems(meetingId, shareToken),
        queryKeys.audioUrl(meetingId, shareToken),
      ];
      dependentKeys.forEach((queryKey) =>
        void queryClient.invalidateQueries({ queryKey })
      );
      if (status === "ready") {
        void queryClient.invalidateQueries({ queryKey: queryKeys.subscriptions });
      }
    }
    lastSeen.current = { id: meetingId, status, summaryStatus };
  }, [meetingId, shareToken, status, summaryStatus, queryClient]);

  return query;
}

/**
 * Restart processing of a failed meeting.
 *
 * @param meetingId - Meeting identifier.
 * @returns Mutation that refetches the meeting once the retry is queued.
 */
export function useReprocessMeeting(meetingId: string) {
  const shareToken = useShareToken();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => reprocessMeeting(meetingId),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: queryKeys.meeting(meetingId, shareToken),
      }),
  });
}

/**
 * Create or refresh the share link of a meeting.
 *
 * @param meetingId - Meeting identifier.
 * @returns Mutation resolving to the share token details.
 */
export function useCreateShareLink(meetingId: string) {
  return useMutation({
    mutationFn: (permission: SharePermission) => createShareLink(meetingId, permission),
  });
}
