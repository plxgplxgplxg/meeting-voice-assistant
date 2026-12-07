"use client";

import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { followEventStream } from "@/lib/event-stream";
import { applyProgressUpdate, type ProgressUpdate } from "@/lib/processing-progress";
import { queryKeys } from "@/lib/query-keys";
import type { Meeting } from "@/types/api";

/**
 * Keep the cached meeting lists current while any of the user's meetings is being processed.
 *
 * One stream reports every processing meeting, so the list can show a progress bar per row without
 * a connection each. ``progress`` events update the cached rows in place; ``settled`` means a
 * meeting finished or failed, so the lists are reloaded to pick up its final data.
 *
 * @param enabled - Whether to hold the stream open (signed in and at least one meeting processing).
 */
export function useMeetingProgressStream(enabled: boolean): void {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();

    void followEventStream({
      path: "/meeting-progress/events",
      signal: controller.signal,
      onFrame: (frame) => {
        if (frame.event === "progress") {
          const update = frame.data as ProgressUpdate;
          queryClient.setQueriesData<Meeting[]>({ queryKey: queryKeys.meetings }, (current) =>
            Array.isArray(current) ? applyProgressUpdate(current, update) : current
          );
        } else if (frame.event === "settled") {
          void queryClient.invalidateQueries({ queryKey: queryKeys.meetings });
        }
      },
    });

    return () => controller.abort();
  }, [enabled, queryClient]);
}
