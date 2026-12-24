import React, { memo } from "react";
import Link from "next/link";
import { Calendar, Clock, FileAudio, Trash2 } from "lucide-react";
import { MeetingStatusBadge } from "@/components/meeting/MeetingStatusBadge";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { displayPercent, stageLabel } from "@/lib/processing-progress";
import { cn, formatDuration } from "@/lib/utils";
import type { Meeting } from "@/types/api";

interface MeetingRowProps {
  meeting: Meeting;
  /** Whether the row is ticked. */
  selected?: boolean;
  /** Shows a checkbox on rows the user may delete; omit to hide selection. */
  onToggleSelect?: (meetingId: string) => void;
  /** Shows a move-to-trash button on rows the user may delete; omit to hide it. */
  onTrash?: (meeting: Meeting) => void;
}

/**
 * One line of the meeting list: checkbox, icon, title with its project, badges, duration, date
 * and a move-to-trash button.
 *
 * Memoised so typing in the search box re-renders only the rows whose data changed.
 *
 * @param props - The meeting to show.
 * @returns A list item linking to the meeting page.
 */
export const MeetingRow = memo(function MeetingRow({ meeting, selected = false, onToggleSelect, onTrash }: MeetingRowProps) {
  const canManage = meeting.my_permission === "manage";
  return (
    <li className={cn("flex items-center transition-colors hover:bg-surface/70", selected && "bg-brand-light/50")}>
      <div className={cn("flex shrink-0 justify-center", onToggleSelect ? "w-11 pl-2" : "w-2")}>
        {canManage && onToggleSelect && (
          <input
            type="checkbox"
            checked={selected}
            onChange={() => onToggleSelect(meeting.id)}
            aria-label={`Chọn ${meeting.title}`}
            className="h-4 w-4 cursor-pointer rounded border-line-strong accent-brand"
          />
        )}
      </div>
      <Link
        href={`/meetings/${meeting.id}`}
        className="flex min-w-0 flex-1 flex-wrap items-center gap-x-4 gap-y-2 py-3.5 pr-2 sm:flex-nowrap"
      >
        <span
          aria-hidden="true"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-surface text-ink-muted"
        >
          <FileAudio className="h-4 w-4" />
        </span>

        <div className="min-w-0 flex-1 basis-48">
          <h2 title={meeting.title} className="truncate text-sm font-medium text-ink">{meeting.title}</h2>
          {meeting.progress ? (
            <div className="mt-1.5 flex items-center gap-2" data-testid="row-progress">
              <ProgressBar percent={meeting.progress.percent} label={`Tiến độ ${meeting.title}`} className="max-w-56 flex-1" />
              <span className="whitespace-nowrap text-xs tabular-nums text-ink-muted">
                {stageLabel(meeting.progress)} · {displayPercent(meeting.progress)}%
              </span>
            </div>
          ) : (
            meeting.project && <span className="block truncate text-xs text-ink-muted">{meeting.project.name}</span>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          {meeting.is_demo && <Badge tone="info">Dữ liệu mẫu</Badge>}
          <MeetingStatusBadge meeting={meeting} />
        </div>

        <div className="flex shrink-0 items-center gap-4 text-[13px] tabular-nums text-ink-muted sm:w-48 sm:justify-end">
          {meeting.duration_seconds > 0 && <span className="flex items-center gap-1.5">
            <Clock aria-hidden="true" className="h-3.5 w-3.5" />
            {formatDuration(meeting.duration_seconds)}
          </span>}
          <span className="flex items-center gap-1.5">
            <Calendar aria-hidden="true" className="h-3.5 w-3.5" />
            {new Date(meeting.scheduled_start ?? meeting.created_at).toLocaleDateString("vi-VN")}
          </span>
        </div>
      </Link>
      <div className={cn("shrink-0", onTrash ? "w-11 pr-2" : "w-2")}>
        {canManage && onTrash && (
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={() => onTrash(meeting)}
            aria-label={`Chuyển ${meeting.title} vào thùng rác`}
            title="Chuyển vào thùng rác"
            className="text-ink-muted hover:bg-danger-soft hover:text-danger-ink"
          >
            <Trash2 aria-hidden="true" className="h-4 w-4" />
          </Button>
        )}
      </div>
    </li>
  );
});
