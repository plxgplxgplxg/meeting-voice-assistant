"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { Check, Pencil, X } from "lucide-react";
import { MeetingFollowUp } from "@/components/meeting-centric/MeetingFollowUp";
import { MeetingStatusBadge } from "@/components/meeting/MeetingStatusBadge";
import { getErrorMessage } from "@/lib/api";
import { displaySpeaker } from "@/lib/speaker-label";
import { speakerKey, type SpeakerRef } from "@/lib/speaker-key";
import { FALLBACK_TONE, type SpeakerTone } from "@/lib/speaker-colors";
import { cn, formatDuration } from "@/lib/utils";
import type { Meeting, MeetingPermission } from "@/types/api";
import type { TimelineSegment } from "./SpeakerTimeline";

interface MeetingDetailsPanelProps {
  meeting: Meeting;
  segments: TimelineSegment[];
  speakerTones: ReadonlyMap<string, SpeakerTone>;
  /** Id of the signed-in user, used to say whether the meeting is theirs. */
  currentUserId: string | null;
  currentUserName: string | null;
  canEdit: boolean;
  onRenameSpeaker: (speaker: SpeakerRef, newLabel: string) => Promise<void>;
}

interface SpeakerSummary {
  key: string;
  label: string;
  turns: number;
  spokenSeconds: number;
}

const PERMISSION_LABELS: Record<MeetingPermission, string> = {
  manage: "Quản lý",
  edit: "Chỉnh sửa",
  view: "Chỉ xem",
};

/**
 * Count the turns and speaking time of each speaker.
 *
 * @param segments - Transcript fragments in chronological order.
 * @returns One summary per speaker, in order of first appearance.
 */
function summarizeSpeakers(segments: readonly TimelineSegment[]): SpeakerSummary[] {
  const summaries = new Map<string, SpeakerSummary>();
  for (const segment of segments) {
    const key = speakerKey(segment);
    const summary = summaries.get(key) ?? { key, label: segment.speaker_label, turns: 0, spokenSeconds: 0 };
    summary.turns += 1;
    summary.spokenSeconds += Math.max(segment.end_time - segment.start_time, 0);
    summaries.set(key, summary);
  }
  return Array.from(summaries.values());
}

interface SpeakerRowProps {
  index: number;
  summary: SpeakerSummary;
  tone: SpeakerTone;
  share: number;
  canEdit: boolean;
  onRename: (speaker: SpeakerRef, newLabel: string) => Promise<void>;
}

/** One speaker: numbered avatar, name with inline rename, and how much they spoke. */
function SpeakerRow({ index, summary, tone, share, canEdit, onRename }: SpeakerRowProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (isEditing) inputRef.current?.select();
  }, [isEditing]);

  const startEditing = (): void => {
    setDraft(displaySpeaker(summary.label));
    setError(null);
    setIsEditing(true);
  };

  const commit = async (): Promise<void> => {
    const next = draft.trim();
    if (!next || next === displaySpeaker(summary.label)) {
      setIsEditing(false);
      return;
    }
    setIsSaving(true);
    try {
      await onRename({ key: summary.key, label: summary.label }, next);
      setIsEditing(false);
    } catch (caught: unknown) {
      setError(getErrorMessage(caught, "Không thể đổi tên người nói."));
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <li className="space-y-1" data-testid="speaker-row">
      <div className="flex items-center gap-3">
        <span
          aria-hidden="true"
          className={cn("flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[13px] font-bold", tone.solid)}
        >
          {index + 1}
        </span>

        {isEditing ? (
          <div className="flex min-w-0 flex-1 items-center gap-1.5">
            <input
              ref={inputRef}
              autoFocus
              value={draft}
              disabled={isSaving}
              aria-label="Tên người nói"
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Escape") setIsEditing(false);
                if (event.key === "Enter") {
                  event.preventDefault();
                  void commit();
                }
              }}
              className="h-8 min-w-0 flex-1 rounded-md border border-line-strong bg-white px-2 text-[13px] font-medium text-ink outline-none focus:border-brand focus:ring-1 focus:ring-brand/30"
            />
            <button
              type="button"
              aria-label="Lưu tên"
              disabled={isSaving}
              onClick={() => void commit()}
              className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-success transition-colors hover:bg-success-soft"
            >
              <Check aria-hidden="true" className="h-4 w-4" />
            </button>
            <button
              type="button"
              aria-label="Hủy đổi tên"
              onClick={() => setIsEditing(false)}
              className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-ink-muted transition-colors hover:bg-surface"
            >
              <X aria-hidden="true" className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <>
            <div className="min-w-0 flex-1">
              <p className="truncate text-[13px] font-medium text-ink">{displaySpeaker(summary.label)}</p>
              <p className="text-[11px] tabular-nums text-ink-muted">
                {formatDuration(summary.spokenSeconds)} · {summary.turns} lượt · {share}%
              </p>
            </div>
            {canEdit && (
              <button
                type="button"
                aria-label={`Đổi tên ${displaySpeaker(summary.label)}`}
                title="Đổi tên người nói"
                onClick={startEditing}
                className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-ink-faint transition-colors hover:bg-surface hover:text-ink"
              >
                <Pencil aria-hidden="true" className="h-3.5 w-3.5" />
              </button>
            )}
          </>
        )}
      </div>
      {error && (
        <p role="alert" className="pl-10 text-xs font-medium text-danger-ink">
          {error}
        </p>
      )}
    </li>
  );
}

/**
 * The "Chi tiết" tab: who spoke and for how long, plus the facts about the recording.
 *
 * @param props - The meeting, its transcript, the speaker colours and the rename callback.
 * @returns The scrollable tab body.
 */
export function MeetingDetailsPanel({
  meeting,
  segments,
  speakerTones,
  currentUserId,
  currentUserName,
  canEdit,
  onRenameSpeaker,
}: MeetingDetailsPanelProps) {
  const speakers = useMemo(() => summarizeSpeakers(segments), [segments]);
  const totalSpoken = speakers.reduce((sum, speaker) => sum + speaker.spokenSeconds, 0);
  const createdAt = new Date(meeting.created_at);
  const owner = currentUserId !== null && meeting.created_by === currentUserId
    ? (currentUserName ? `${currentUserName} (bạn)` : "Bạn")
    : meeting.created_by === null ? "Không rõ" : "Thành viên khác";

  const rows: { label: string; value: React.ReactNode }[] = [
    { label: "Thời lượng", value: formatDuration(meeting.duration_seconds) },
    {
      label: "Ngày ghi",
      value: Number.isNaN(createdAt.getTime())
        ? "--"
        : `${createdAt.toLocaleDateString("vi-VN")} ${createdAt.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}`,
    },
    { label: "Người tạo", value: owner },
    { label: "Quyền của bạn", value: PERMISSION_LABELS[meeting.my_permission] },
    { label: "Trạng thái", value: <MeetingStatusBadge meeting={meeting} /> },
  ];

  return (
    <div className="h-full space-y-6 overflow-y-auto p-4" data-testid="details-tab">
      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-[15px] font-bold text-ink">Người nói</h2>
          <span className="text-[13px] font-medium text-ink-muted">{speakers.length} người</span>
        </div>
        {speakers.length === 0 ? (
          <p className="text-[13px] text-ink-muted">Chưa có người nói nào được nhận diện.</p>
        ) : (
          <ul className="space-y-3">
            {speakers.map((summary, index) => (
              <SpeakerRow
                key={summary.key}
                index={index}
                summary={summary}
                tone={speakerTones.get(summary.key) ?? FALLBACK_TONE}
                share={totalSpoken > 0 ? Math.round((summary.spokenSeconds / totalSpoken) * 100) : 0}
                canEdit={canEdit}
                onRename={onRenameSpeaker}
              />
            ))}
          </ul>
        )}
      </section>

      <section className="border-t border-line pt-5">
        <h2 className="mb-3 text-[15px] font-bold text-ink">Thông tin bản ghi</h2>
        <dl className="space-y-2.5">
          {rows.map((row) => (
            <div key={row.label} className="flex items-center justify-between gap-5">
              <dt className="shrink-0 text-[13px] font-medium text-ink-muted">{row.label}</dt>
              <dd className="min-w-0 truncate text-right text-[13px] font-medium text-ink">{row.value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <MeetingFollowUp meeting={meeting} />
    </div>
  );
}
