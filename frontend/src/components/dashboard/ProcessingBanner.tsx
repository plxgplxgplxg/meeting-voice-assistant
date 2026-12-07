import React from "react";
import Link from "next/link";
import { ChevronRight } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { StatusDot } from "@/components/ui/Badge";
import { buttonStyles } from "@/components/ui/Button";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { statusLabel } from "@/lib/meeting-status";
import { displayPercent, stageLabel } from "@/lib/processing-progress";
import type { Meeting } from "@/types/api";

/**
 * Live banner for a meeting the backend is still processing, with a one-click way back.
 *
 * @param props - The meeting being processed.
 * @returns The banner.
 */
export function ProcessingBanner({ meeting }: { meeting: Meeting }) {
  return (
    <Alert
      tone="warning"
      action={
        <Link
          href={`/meetings/${meeting.id}`}
          className={buttonStyles({ variant: "primary", size: "sm", className: "shrink-0" })}
        >
          <span>Xem Tiến Trình</span>
          <ChevronRight aria-hidden="true" className="h-3.5 w-3.5" />
        </Link>
      }
    >
      <div className="flex items-start gap-3">
        <span className="mt-1.5">
          <StatusDot tone="warning" live />
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="truncate text-sm font-medium">Đang xử lý: {meeting.title}</h3>
          <p className="mt-0.5 text-[13px] opacity-80">
            {meeting.progress ? `${stageLabel(meeting.progress)} · ${displayPercent(meeting.progress)}%` : statusLabel(meeting.status)}
          </p>
          {meeting.progress && (
            <ProgressBar percent={meeting.progress.percent} label="Tiến độ xử lý" className="mt-1.5 max-w-sm" />
          )}
        </div>
      </div>
    </Alert>
  );
}
