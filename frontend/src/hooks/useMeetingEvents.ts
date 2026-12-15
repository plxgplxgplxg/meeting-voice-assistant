"use client";

import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { followEventStream } from "@/lib/event-stream";
import {
  mergeSegments,
  type EventFrame,
  type SegmentBatchItem,
  type StreamSegment,
} from "@/lib/meeting-events";
import { isProcessingStatus } from "@/lib/meeting-status";
import { queryKeys } from "@/lib/query-keys";
import { useShareToken } from "@/lib/share-token";
import type { Meeting, ProcessingProgress } from "@/types/api";

export interface MeetingEventsState {
  connected: boolean;
  draft: StreamSegment[];
  final: StreamSegment[];
}

interface StatusPayload {
  status: Meeting["status"];
  summary_status: Meeting["summary_status"];
  index_status: Meeting["index_status"];
  transcript_revision: number;
  failure_reason: string | null;
}

interface ProgressPayload {
  percent: number;
  stage: ProcessingProgress["stage"];
}

interface SegmentPayload {
  kind: "draft" | "final";
  revision: number;
  items: SegmentBatchItem[];
}

const EMPTY_STATE: MeetingEventsState = { connected: false, draft: [], final: [] };
/**
 * Follow a meeting through Server-Sent Events while it is being recorded or processed.
 *
 * Status changes are written into the meeting query so the page updates without polling; segments
 * arrive as they exist, a draft transcript while recording and the official one while processing.
 * The stream reconnects with backoff and resumes after the last event it received.
 *
 * @param meetingId - Meeting to follow.
 * @param enabled - Whether to hold the stream open; turn it off once the meeting is settled.
 * @returns Connection flag and the segments received so far.
 */
export function useMeetingEvents(meetingId: string, enabled: boolean): MeetingEventsState {
  const queryClient = useQueryClient();
  const shareToken = useShareToken();
  const [state, setState] = useState<MeetingEventsState>(EMPTY_STATE);
  const lastEventId = useRef<string | null>(null);
  const finalRevision = useRef<number | null>(null);

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const { signal } = controller;
    const meetingKey = queryKeys.meeting(meetingId, shareToken);

    const applyStatus = (payload: StatusPayload): void => {
      queryClient.setQueryData<Meeting>(meetingKey, (current) =>
        current
          ? {
              ...current,
              status: payload.status,
              summary_status: payload.summary_status,
              index_status: payload.index_status,
              transcript_revision: payload.transcript_revision,
              failure_reason: payload.failure_reason,
              progress: isProcessingStatus(payload.status) ? current.progress ?? null : null,
            }
          : current
      );
    };

    const applyProgress = (payload: ProgressPayload): void => {
      queryClient.setQueryData<Meeting>(meetingKey, (current) =>
        current ? { ...current, progress: { percent: payload.percent, stage: payload.stage } } : current
      );
    };

    const applySegments = (payload: SegmentPayload): void => {
      setState((current) => {
        if (payload.kind === "draft") {
          return { ...current, draft: mergeSegments(current.draft, payload.items) };
        }
        const replaced = finalRevision.current !== null && finalRevision.current !== payload.revision;
        finalRevision.current = payload.revision;
        const base = replaced ? [] : current.final;
        return { ...current, draft: [], final: mergeSegments(base, payload.items) };
      });
    };

    const handleFrame = (frame: EventFrame): boolean => {
      if (frame.id) lastEventId.current = frame.id;
      switch (frame.event) {
        case "status":
          applyStatus(frame.data as StatusPayload);
          break;
        case "progress":
          applyProgress(frame.data as ProgressPayload);
          break;
        case "segment":
          applySegments(frame.data as SegmentPayload);
          break;
        case "transcript.replaced":
          finalRevision.current = null;
          setState((current) => ({ ...current, final: [] }));
          void queryClient.invalidateQueries({ queryKey: queryKeys.transcript(meetingId, shareToken) });
          break;
        case "room":
          void queryClient.invalidateQueries({ queryKey: ["meeting-room", meetingId] });
          if ((frame.data as { kind?: string })?.kind === "meeting.ended") {
            void queryClient.invalidateQueries({ queryKey: meetingKey });
          }
          break;
        case "gone":
          void queryClient.invalidateQueries({ queryKey: queryKeys.meetings });
          return true;
        default:
          break;
      }
      return false;
    };

    void followEventStream({
      path: `/meetings/${meetingId}/events`,
      signal,
      onFrame: handleFrame,
      getLastEventId: () => lastEventId.current,
      onConnectionChange: (connected) => setState((current) => ({ ...current, connected })),
    });
    return () => {
      controller.abort();
      setState((current) => ({ ...current, connected: false }));
    };
  }, [enabled, meetingId, shareToken, queryClient]);

  return state;
}
