"use client";

import React from "react";
import Link from "next/link";
import { Mic, RotateCcw } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { StatusDot } from "@/components/ui/Badge";
import { Button, buttonStyles } from "@/components/ui/Button";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { Spinner } from "@/components/ui/Spinner";
import { useReprocessMeeting } from "@/hooks/useMeeting";
import { getErrorMessage } from "@/lib/api";
import { isProcessingStatus, statusLabel } from "@/lib/meeting-status";
import { displayPercent, stageLabel } from "@/lib/processing-progress";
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

  if (meeting.status === "recording") {
    return (
      <Alert
        tone="info"
        action={
          meeting.my_permission === "manage" ? (
            <Link href="/live/record" className={buttonStyles({ size: "sm" })}>
              <Mic aria-hidden="true" className="h-3.5 w-3.5" />
              <span>Tiếp tục ghi</span>
            </Link>
          ) : undefined
        }
      >
        <div className="flex items-center gap-3">
          <StatusDot tone="danger" live />
          <div>
            <h4 className="text-sm font-medium">Bản Ghi Đang Được Ghi Âm</h4>
            <p className="mt-0.5 text-[13px]">
              Bản ghi tạm hiện bên dưới, chưa phân biệt người nói. Sau khi dừng ghi, hệ thống sẽ phiên âm chính thức và thay thế bản này.
            </p>
          </div>
        </div>
      </Alert>
    );
  }

  if (isProcessingStatus(meeting.status)) {
    return (
      <Alert tone="warning" action={<Spinner />}>
        <div className="flex items-center gap-3">
          <StatusDot tone="warning" live />
          <div className="min-w-0 flex-1">
            <div className="flex items-baseline justify-between gap-3">
              <h4 className="text-sm font-medium">{meeting.progress ? stageLabel(meeting.progress) : statusLabel(meeting.status)}</h4>
              {meeting.progress && (
                <span data-testid="progress-percent" className="text-sm font-semibold tabular-nums">
                  {displayPercent(meeting.progress)}%
                </span>
              )}
            </div>
            {meeting.progress && (
              <ProgressBar percent={meeting.progress.percent} label="Tiến độ xử lý" className="mt-1.5" />
            )}
            <p className="mt-1 text-[13px]">
              Bạn có thể rời trang, hệ thống vẫn tiếp tục xử lý.
              {meeting.progress && <span className="opacity-70"> Tiến độ là ước tính.</span>}
            </p>
          </div>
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
          {getErrorMessage(reprocess.error, "Không thể xử lý lại bản ghi.")}
        </p>
      )}
    </Alert>
  );
}
