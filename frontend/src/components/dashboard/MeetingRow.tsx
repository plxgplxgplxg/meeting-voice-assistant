import React, { memo } from "react";
import Link from "next/link";
import { Calendar, Clock, FileAudio } from "lucide-react";
import { MeetingStatusBadge } from "@/components/meeting/MeetingStatusBadge";
import { Badge } from "@/components/ui/Badge";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { displayPercent, stageLabel } from "@/lib/processing-progress";
import { formatDuration } from "@/lib/utils";
import type { Meeting } from "@/types/api";

/**
 * One line of the meeting list: icon, title with id, badges, duration and creation date.
 *
 * Memoised so typing in the search box re-renders only the rows whose data changed.
 *
 * @param props - The meeting to show.
 * @returns A list item linking to the meeting page.
 */
export const MeetingRow = memo(function MeetingRow({ meeting }: { meeting: Meeting }) {
  return (
    <li>
      <Link
        href={`/meetings/${meeting.id}`}
        className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3.5 transition-colors hover:bg-surface/70 sm:flex-nowrap"
      >
        <span
          aria-hidden="true"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-surface text-ink-muted"
        >
          <FileAudio className="h-4 w-4" />
        </span>

        <div className="min-w-0 flex-1 basis-48">
          <h3 title={meeting.title} className="truncate text-sm font-medium text-ink">{meeting.title}</h3>
          {meeting.progress ? (
            <div className="mt-1.5 flex items-center gap-2" data-testid="row-progress">
              <ProgressBar percent={meeting.progress.percent} label={`Tiến độ ${meeting.title}`} className="max-w-56 flex-1" />
              <span className="whitespace-nowrap text-xs tabular-nums text-ink-muted">
                {stageLabel(meeting.progress)} · {displayPercent(meeting.progress)}%
              </span>
            </div>
          ) : (
            <span className="font-mono text-xs text-ink-muted">#{meeting.id.slice(0, 8)}</span>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          {meeting.is_demo && <Badge tone="info">Dữ Liệu Mẫu</Badge>}
          <MeetingStatusBadge status={meeting.status} />
        </div>

        <div className="flex shrink-0 items-center gap-4 text-[13px] tabular-nums text-ink-muted sm:w-48 sm:justify-end">
          <span className="flex items-center gap-1.5">
            <Clock aria-hidden="true" className="h-3.5 w-3.5" />
            {formatDuration(meeting.duration_seconds || 0)}
          </span>
          <span className="flex items-center gap-1.5">
            <Calendar aria-hidden="true" className="h-3.5 w-3.5" />
            {new Date(meeting.created_at).toLocaleDateString("vi-VN")}
          </span>
        </div>
      </Link>
    </li>
  );
});
