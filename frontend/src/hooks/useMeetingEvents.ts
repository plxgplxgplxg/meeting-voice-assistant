"use client";

import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { fetchStream, isApiError } from "@/lib/api/client";
import {
  backoffDelay,
  mergeSegments,
  parseEventFrames,
  type EventFrame,
  type SegmentBatchItem,
  type StreamSegment,
} from "@/lib/meeting-events";
import { queryKeys } from "@/lib/query-keys";
import { useShareToken } from "@/lib/share-token";
import type { Meeting } from "@/types/api";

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

interface SegmentPayload {
  kind: "draft" | "final";
  revision: number;
  items: SegmentBatchItem[];
}

const EMPTY_STATE: MeetingEventsState = { connected: false, draft: [], final: [] };
const RETRYABLE_CLIENT_ERRORS = new Set([408, 425, 429]);

function wait(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const timer = setTimeout(resolve, ms);
    signal.addEventListener("abort", () => {
      clearTimeout(timer);
      resolve();
    }, { once: true });
  });
}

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
            }
          : current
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
        case "segment":
          applySegments(frame.data as SegmentPayload);
          break;
        case "transcript.replaced":
          finalRevision.current = null;
          setState((current) => ({ ...current, final: [] }));
          void queryClient.invalidateQueries({ queryKey: queryKeys.transcript(meetingId, shareToken) });
          break;
        case "gone":
          void queryClient.invalidateQueries({ queryKey: queryKeys.meetings });
          return true;
        default:
          break;
      }
      return false;
    };

    const consume = async (response: Response): Promise<boolean> => {
      if (!response.body) return false;
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) return false;
        buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
        const parsed = parseEventFrames(buffer);
        buffer = parsed.rest;
        for (const frame of parsed.frames) {
          if (handleFrame(frame)) return true;
        }
      }
    };

    const run = async (): Promise<void> => {
      let failures = 0;
      while (!signal.aborted) {
        try {
          const headers: Record<string, string> = { Accept: "text/event-stream" };
          if (lastEventId.current) headers["Last-Event-ID"] = lastEventId.current;
          const response = await fetchStream(`/meetings/${meetingId}/events`, { signal, headers });
          failures = 0;
          setState((current) => ({ ...current, connected: true }));
          if (await consume(response)) return;
        } catch (error: unknown) {
          if (signal.aborted) return;
          const permanent =
            isApiError(error) && error.status >= 400 && error.status < 500 && !RETRYABLE_CLIENT_ERRORS.has(error.status);
          if (permanent) break;
          failures += 1;
        }
        setState((current) => ({ ...current, connected: false }));
        if (failures === 0) failures = 1;
        await wait(backoffDelay(failures), signal);
      }
      setState((current) => ({ ...current, connected: false }));
    };

    void run();
    return () => {
      controller.abort();
      setState((current) => ({ ...current, connected: false }));
    };
  }, [enabled, meetingId, shareToken, queryClient]);

  return state;
}
