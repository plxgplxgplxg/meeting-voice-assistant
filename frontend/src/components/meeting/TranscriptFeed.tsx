"use client";

import React, { memo, useEffect, useMemo, useRef, useState } from "react";
import { ArrowDownCircle, Check, Edit2, Play, Search, Trash2, User, X } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input, TextArea } from "@/components/ui/Field";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { useStableCallback } from "@/hooks/useStableCallback";
import { getErrorMessage } from "@/lib/api";
import { cn, formatDuration } from "@/lib/utils";
import type { TimelineSegment } from "./SpeakerTimeline";

interface TranscriptFeedProps {
  segments: TimelineSegment[];
  currentTime: number;
  onSegmentClick: (segment: TimelineSegment) => void;
  onUpdateContent?: (segmentId: string, newContent: string) => Promise<void>;
  onRenameSpeaker?: (oldSpeaker: string, newSpeaker: string) => Promise<void>;
  onDeleteSegment?: (segmentId: string) => Promise<void>;
  readOnly?: boolean;
}

interface SegmentRowProps {
  segment: TimelineSegment;
  isActive: boolean;
  readOnly: boolean;
  canDelete: boolean;
  onSeek: (segment: TimelineSegment) => void;
  onRename: (speaker: string) => void;
  onSave: (segmentId: string, content: string) => Promise<boolean>;
  onDelete: (segmentId: string) => void;
}

/**
 * One speaker turn with inline editing.
 *
 * Memoised and self-contained (the edit draft lives here), so while audio plays only the rows
 * whose active state changed re-render instead of the whole transcript.
 */
const SegmentRow = memo(function SegmentRow({
  segment,
  isActive,
  readOnly,
  canDelete,
  onSeek,
  onRename,
  onSave,
  onDelete,
}: SegmentRowProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [draft, setDraft] = useState("");

  const startEdit = (): void => {
    if (readOnly) return;
    setDraft(segment.content);
    setIsEditing(true);
  };

  const save = async (): Promise<void> => {
    if (await onSave(segment.id, draft)) setIsEditing(false);
  };

  return (
    <div
      data-active={isActive}
      className={cn(
        "row-auto group rounded-xl p-3 transition-colors",
        isActive ? "bg-surface" : "hover:bg-surface/60"
      )}
    >
      <div className="mb-1.5 flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <button
            type="button"
            onClick={() => !readOnly && onRename(segment.speaker_label)}
            title="Bấm để đổi tên người nói"
            className="flex items-center gap-1.5 rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-ink shadow-hairline transition-shadow hover:shadow-hairline-hover"
          >
            <User aria-hidden="true" className="h-3 w-3 text-ink-muted" />
            <span>{segment.speaker_label}</span>
          </button>

          <button
            type="button"
            onClick={() => onSeek(segment)}
            className="flex items-center gap-1 whitespace-nowrap font-mono text-xs tabular-nums text-ink-muted transition-colors hover:text-ink"
          >
            <Play aria-hidden="true" className="h-2.5 w-2.5 fill-current" />
            <span>
              {formatDuration(segment.start_time)} - {formatDuration(segment.end_time)}
            </span>
          </button>
        </div>

        {!readOnly && (
          <div className="flex items-center gap-0.5 opacity-70 transition-opacity hover:opacity-100">
            <Button variant="ghost" size="icon-sm" onClick={startEdit} title="Chỉnh sửa nội dung">
              <Edit2 aria-hidden="true" className="h-3.5 w-3.5" />
            </Button>
            {canDelete && (
              <Button
                variant="ghost"
                size="icon-sm"
                onClick={() => onDelete(segment.id)}
                title="Xóa đoạn này"
                className="hover:bg-danger-soft hover:text-danger-ink"
              >
                <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
              </Button>
            )}
          </div>
        )}
      </div>

      {isEditing ? (
        <div className="mt-2 space-y-2">
          <TextArea rows={2} value={draft} onChange={(e) => setDraft(e.target.value)} />
          <div className="flex justify-end gap-2">
            <Button variant="ghost" size="sm" onClick={() => setIsEditing(false)}>
              Hủy
            </Button>
            <Button variant="primary" size="sm" onClick={() => void save()}>
              <Check aria-hidden="true" className="h-3.5 w-3.5" />
              <span>Lưu</span>
            </Button>
          </div>
        </div>
      ) : (
        <p
          onDoubleClick={startEdit}
          className="cursor-pointer select-text text-sm leading-relaxed text-ink-soft"
        >
          {segment.content}
        </p>
      )}
    </div>
  );
});

interface RenameSpeakerModalProps {
  speaker: string;
  error: string | null;
  onSubmit: (newName: string) => void;
  onClose: () => void;
}

function RenameSpeakerModal({ speaker, error, onSubmit, onClose }: RenameSpeakerModalProps) {
  const [name, setName] = useState(speaker);

  return (
    <Modal
      title="Đổi Tên Người Nói"
      subtitle={<strong className="text-ink">{speaker}</strong>}
      size="sm"
      showCloseButton={false}
      onClose={onClose}
    >
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (name.trim()) onSubmit(name.trim());
        }}
        className="space-y-4 pt-2"
      >
        <Input
          type="text"
          required
          autoFocus
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Ví dụ: Giám Đốc An"
        />
        {error && (
          <p role="alert" className="text-[13px] font-medium text-danger-ink">
            {error}
          </p>
        )}
        <ModalActions>
          <Button variant="ghost" onClick={onClose}>
            Hủy
          </Button>
          <Button type="submit" variant="primary" disabled={!name.trim()}>
            Cập Nhật
          </Button>
        </ModalActions>
      </form>
    </Modal>
  );
}

/**
 * Searchable, editable transcript that follows the audio playback.
 *
 * @param props - Segments, playback position and the edit callbacks; ``readOnly`` hides edits.
 * @returns The transcript card.
 */
export function TranscriptFeed({
  segments,
  currentTime,
  onSegmentClick,
  onUpdateContent,
  onRenameSpeaker,
  onDeleteSegment,
  readOnly = false,
}: TranscriptFeedProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [autoScroll, setAutoScroll] = useState(true);
  const [actionError, setActionError] = useState<string | null>(null);
  const [renameTarget, setRenameTarget] = useState<string | null>(null);
  const [renameError, setRenameError] = useState<string | null>(null);
  const listRef = useRef<HTMLDivElement | null>(null);

  const query = searchQuery.trim().toLowerCase();
  const filteredSegments = useMemo(
    () =>
      query
        ? segments.filter(
            (segment) =>
              segment.content.toLowerCase().includes(query) ||
              segment.speaker_label.toLowerCase().includes(query)
          )
        : segments,
    [segments, query]
  );

  const firstActiveId =
    segments.find((segment) => currentTime >= segment.start_time && currentTime <= segment.end_time)?.id ??
    null;

  // Scroll only when the active segment changes, not on every playback tick.
  useEffect(() => {
    if (!autoScroll || !firstActiveId) return;
    listRef.current
      ?.querySelector('[data-active="true"]')
      ?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [firstActiveId, autoScroll]);

  const handleSave = useStableCallback(async (segmentId: string, content: string): Promise<boolean> => {
    if (!onUpdateContent) return false;
    setActionError(null);
    try {
      await onUpdateContent(segmentId, content);
      return true;
    } catch (error: unknown) {
      setActionError(getErrorMessage(error, "Không thể cập nhật đoạn phiên âm."));
      return false;
    }
  });

  const handleDelete = useStableCallback(async (segmentId: string): Promise<void> => {
    if (!onDeleteSegment) return;
    setActionError(null);
    try {
      await onDeleteSegment(segmentId);
    } catch (error: unknown) {
      setActionError(getErrorMessage(error, "Không thể xóa đoạn phiên âm."));
    }
  });

  const handleOpenRename = useStableCallback((speaker: string): void => {
    setRenameError(null);
    setRenameTarget(speaker);
  });

  const handleSeek = useStableCallback((segment: TimelineSegment): void => onSegmentClick(segment));

  const handleConfirmRename = async (newName: string): Promise<void> => {
    if (!onRenameSpeaker || !renameTarget) return;
    setRenameError(null);
    try {
      await onRenameSpeaker(renameTarget, newName);
      setRenameTarget(null);
    } catch (error: unknown) {
      setRenameError(getErrorMessage(error, "Không thể đổi tên người nói."));
    }
  };

  return (
    <Card padded={false} className="flex h-full max-h-[700px] flex-col overflow-hidden">
      <div className="flex items-center justify-between gap-3 border-b border-line p-4">
        <div className="max-w-sm flex-1">
          <Input
            type="text"
            leadingIcon={Search}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Tìm kiếm nội dung hoặc người nói..."
            className="h-9"
          />
        </div>

        <Button
          variant={autoScroll ? "primary" : "secondary"}
          size="sm"
          aria-pressed={autoScroll}
          onClick={() => setAutoScroll((value) => !value)}
          title="Tự động cuộn theo tiến trình phát"
        >
          <ArrowDownCircle aria-hidden="true" className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Cuộn Tự Động</span>
        </Button>
      </div>

      {actionError && (
        <Alert
          className="mx-4 mt-3"
          action={
            <Button variant="ghost" size="icon-sm" aria-label="Đóng thông báo" onClick={() => setActionError(null)}>
              <X aria-hidden="true" className="h-3.5 w-3.5" />
            </Button>
          }
        >
          {actionError}
        </Alert>
      )}

      <div ref={listRef} className="flex-1 space-y-1 overflow-y-auto p-3">
        {filteredSegments.length === 0 ? (
          <div className="py-12 text-center text-sm text-ink-muted">Không có đoạn phù hợp</div>
        ) : (
          filteredSegments.map((segment) => (
            <SegmentRow
              key={segment.id}
              segment={segment}
              isActive={currentTime >= segment.start_time && currentTime <= segment.end_time}
              readOnly={readOnly}
              canDelete={onDeleteSegment !== undefined}
              onSeek={handleSeek}
              onRename={handleOpenRename}
              onSave={handleSave}
              onDelete={handleDelete}
            />
          ))
        )}
      </div>

      {renameTarget && (
        <RenameSpeakerModal
          speaker={renameTarget}
          error={renameError}
          onSubmit={(name) => void handleConfirmRename(name)}
          onClose={() => setRenameTarget(null)}
        />
      )}
    </Card>
  );
}
