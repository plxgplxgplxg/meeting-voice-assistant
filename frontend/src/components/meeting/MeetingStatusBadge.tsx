import React from "react";
import { isProcessingStatus, statusLabel, statusTone } from "@/lib/meeting-status";
import { Badge } from "@/components/ui/Badge";
import type { Meeting } from "@/types/api";

/**
 * Badge showing where a meeting is: planned, live, in the processing pipeline or done.
 *
 * The processing status of a meeting that has not been recorded is always ``draft``, so its
 * phase decides the label there.
 *
 * @param props - The meeting to describe.
 * @returns A tone-coloured badge that pulses while the backend is still working.
 */
export function MeetingStatusBadge({ meeting }: { meeting: Pick<Meeting, "status" | "phase"> }) {
  if (meeting.phase === "live") return <Badge tone="danger">Đang họp</Badge>;
  if (meeting.phase === "scheduled") return <Badge>Đã lên lịch</Badge>;
  if (meeting.phase === "cancelled") return <Badge>Đã hủy</Badge>;
  return (
    <Badge tone={statusTone(meeting.status)} pulse={isProcessingStatus(meeting.status)}>
      {statusLabel(meeting.status)}
    </Badge>
  );
}
