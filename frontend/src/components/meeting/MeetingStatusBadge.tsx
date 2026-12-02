import React from "react";
import { isProcessingStatus, statusLabel, statusTone, type MeetingStatus } from "@/lib/meeting-status";
import { Badge } from "@/components/ui/Badge";

/**
 * Badge showing where a meeting is in the processing pipeline.
 *
 * @param props - The meeting status reported by the API.
 * @returns A tone-coloured badge that pulses while the backend is still working.
 */
export function MeetingStatusBadge({ status }: { status: MeetingStatus }) {
  return (
    <Badge tone={statusTone(status)} pulse={isProcessingStatus(status)}>
      {statusLabel(status)}
    </Badge>
  );
}
