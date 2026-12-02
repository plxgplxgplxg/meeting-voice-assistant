"use client";

import React from "react";
import { RotateCcw } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { StatusDot } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { useReprocessMeeting } from "@/hooks/useMeeting";
import { getErrorMessage } from "@/lib/api";
import { isProcessingStatus, statusLabel } from "@/lib/meeting-status";
import type { Meeting } from "@/types/api";

interface MeetingStatusBannerProps {
  meeting: Meeting;
}

/**
 * Live banner for a processing meeting, or failure banner with retry.
 *
 * @param props - The meeting whose status is shown.
 * @returns A banner, or null when the meeting needs none.
 */
export function MeetingStatusBanner({ meeting }: MeetingStatusBannerProps) {
  const reprocess = useReprocessMeeting(meeting.id);

  if (isProcessingStatus(meeting.status)) {
    return (
      <Alert tone="warning" action={<Spinner />}>
        <div className="flex items-center gap-3">
          <StatusDot tone="warning" live />
          <h4 className="text-sm font-medium">{statusLabel(meeting.status)}</h4>
        </div>
      </Alert>
    );
  }

  if (meeting.status !== "failed") return null;

  return (
    <Alert
      action={
        <Button variant="danger" size="sm" loading={reprocess.isPending} onClick={() => reprocess.mutate()} className="shrink-0">
          {!reprocess.isPending && <RotateCcw aria-hidden="true" className="h-3.5 w-3.5" />}
          <span>Thử Lại</span>
        </Button>
      }
    >
      <h4 className="text-sm font-medium">Xử Lý Thất Bại</h4>
      {meeting.failure_reason && <p className="mt-0.5 text-[13px]">{meeting.failure_reason}</p>}
      {reprocess.isError && (
        <p className="mt-0.5 text-[13px] font-medium">
          {getErrorMessage(reprocess.error, "Không thể xử lý lại cuộc họp.")}
        </p>
      )}
    </Alert>
  );
}
