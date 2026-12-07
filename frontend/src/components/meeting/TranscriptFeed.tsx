"use client";

import React, { memo, useEffect, useMemo, useRef, useState } from "react";
import { ArrowDownCircle, Check, Edit2, Play, Search, Trash2, User, X } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { Input, TextArea } from "@/components/ui/Field";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { useStableCallback } from "@/hooks/useStableCallback";
import { getErrorMessage } from "@/lib/api";
import { displaySpeaker } from "@/lib/speaker-label";
import { findMatches, foldText } from "@/lib/text-fold";
import { groupTranscriptSegments, type TranscriptGroup } from "@/lib/transcript-groups";
import { cn, formatDuration } from "@/lib/utils";
import type { Citation } from "@/types/api";
import type { TimelineSegment } from "./SpeakerTimeline";

interface TranscriptFeedProps {
  segments: TimelineSegment[];
  currentTime: number;
  citationTarget?: { citation: Citation; request: number } | null;
  onSegmentClick: (segment: TimelineSegment) => void;
  onUpdateContent?: (segmentId: string, newContent: string) => Promise<void>;
  onRenameSpeaker?: (oldSpeaker: string, newSpeaker: string) => Promise<void>;
  onDeleteSegment?: (segmentId: string) => Promise<void>;
  readOnly?: boolean;
}

/**
 * Text with every occurrence of the search query wrapped in ``<mark>``.
 *
 * @param props - The text and the raw query; a blank query renders the text unchanged.
 * @returns The text with highlighted fragments.
 */
function Highlighted({ text, query }: { text: string; query: string }) {
  const ranges = findMatches(text, query);
  if (ranges.length === 0) return <>{text}</>;
  const parts: React.ReactNode[] = [];
  let cursor = 0;
  ranges.forEach((range, index) => {
    if (range.start > cursor) parts.push(text.slice(cursor, range.start));
    parts.push(
      <mark key={index} className="rounded-sm bg-warning-soft px-0.5 text-ink">
        {text.slice(range.start, range.end)}
      </mark>
    );
    cursor = range.end;
  });
  if (cursor < text.length) parts.push(text.slice(cursor));
  return <>{parts}</>;
}

interface SegmentRowProps {
  segment: TimelineSegment;
  isActive: boolean;
  readOnly: boolean;
  canDelete: boolean;
  isCited: boolean;
  highlight: string;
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
  isCited,
  highlight,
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
      data-segment-id={segment.id}
      data-citation-target={isCited || undefined}
      tabIndex={-1}
      className={cn(
        "row-auto group rounded-xl p-3 transition-colors",
        isCited ? "bg-surface ring-2 ring-ink/30" : isActive ? "bg-surface" : "hover:bg-surface/60"
      )}
    >
      <div className="mb-1.5 flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <button
            type="button"
            onClick={() => !readOnly && onRename(segment.speaker_label)}
            title="Bấm để đổi tên người nói"
            className="flex min-h-6 items-center gap-1.5 rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-ink shadow-hairline transition-shadow hover:shadow-hairline-hover"
          >
            <User aria-hidden="true" className="h-3 w-3 text-ink-muted" />
            <span><Highlighted text={displaySpeaker(segment.speaker_label)} query={highlight} /></span>
          </button>

          <button
            type="button"
            onClick={() => onSeek(segment)}
            aria-label={`Phát đoạn từ ${formatDuration(segment.start_time)} - ${formatDuration(segment.end_time)}`}
            className="flex min-h-6 items-center gap-1 whitespace-nowrap font-mono text-xs tabular-nums text-ink-muted transition-colors hover:text-ink"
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
          <Highlighted text={segment.content} query={highlight} />
        </p>
      )}
    </div>
  );
});

interface GroupRowProps extends Omit<SegmentRowProps, "segment" | "isActive" | "isCited" | "highlight"> {
  highlight: string;
  group: TranscriptGroup<TimelineSegment>;
  activeId: string | null;
  citedId?: string;
}

/** Show adjacent fragments as one turn while retaining fragment-level actions and IDs. */
const GroupRow = memo(function GroupRow({
  group, activeId, citedId, highlight, readOnly, canDelete, onSeek, onRename, onSave, onDelete,
}: GroupRowProps) {
  const [showSegments, setShowSegments] = useState(false);
  return (
    <div className="rounded-xl p-3 hover:bg-surface/60" data-transcript-group>
      <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => !readOnly && onRename(group.speaker)}
            className="flex min-h-6 items-center gap-1.5 rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-ink shadow-hairline"
            title={readOnly ? displaySpeaker(group.speaker) : "Bấm để đổi tên người nói"}
          >
            <User aria-hidden="true" className="h-3 w-3 text-ink-muted" />
            <span><Highlighted text={displaySpeaker(group.speaker)} query={highlight} /></span>
          </button>
          <button
            type="button"
            onClick={() => onSeek(group.segments[0])}
            aria-label={`Phát từ ${formatDuration(group.start)} - ${formatDuration(group.end)}`}
            className="flex min-h-6 items-center gap-1 font-mono text-xs tabular-nums text-ink-muted hover:text-ink"
          >
            <Play aria-hidden="true" className="h-2.5 w-2.5 fill-current" />
            {formatDuration(group.start)} - {formatDuration(group.end)}
          </button>
        </div>
        {!readOnly && (
          <button
            type="button"
            onClick={() => setShowSegments((value) => !value)}
            aria-expanded={showSegments}
            className="inline-flex min-h-6 items-center text-xs font-medium text-ink-muted underline underline-offset-2 hover:text-ink"
          >
            {showSegments ? "Đóng chỉnh sửa" : "Sửa từng đoạn"}
          </button>
        )}
      </div>
      <p className="text-sm leading-relaxed text-ink-soft">
        {group.segments.map((segment, index) => (
          <React.Fragment key={segment.id}>
            {index > 0 && " "}
            <span
              data-segment-id={segment.id}
              data-active={segment.id === activeId}
              data-citation-target={segment.id === citedId || undefined}
              tabIndex={-1}
              onDoubleClick={() => onSeek(segment)}
              title={`Nhấp đúp để phát từ ${formatDuration(segment.start_time)}`}
              className={cn(
                "rounded-sm transition-colors",
                segment.id === citedId ? "bg-info-soft ring-2 ring-info-line" :
                  segment.id === activeId ? "bg-surface-hover" : ""
              )}
            >
              <Highlighted text={segment.content} query={highlight} />
            </span>
          </React.Fragment>
        ))}
      </p>
      {showSegments && (
        <div className="mt-2 border-l border-line pl-2">
          {group.segments.map((segment) => (
            <SegmentRow
              key={segment.id}
              segment={segment}
              isActive={segment.id === activeId}
              isCited={segment.id === citedId}
              highlight={highlight}
              readOnly={readOnly}
              canDelete={canDelete}
              onSeek={onSeek}
              onRename={onRename}
              onSave={onSave}
              onDelete={onDelete}
            />
          ))}
        </div>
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
  const [name, setName] = useState(displaySpeaker(speaker));

  return (
    <Modal
      title="Đổi Tên Người Nói"
      subtitle={<strong className="text-ink">{displaySpeaker(speaker)}</strong>}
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
  citationTarget = null,
  onSegmentClick,
  onUpdateContent,
  onRenameSpeaker,
  onDeleteSegment,
  readOnly = false,
}: TranscriptFeedProps) {
  const [search, setSearch] = useState({ value: "", citationRequest: 0 });
  const [autoScroll, setAutoScroll] = useState(true);
  const [actionError, setActionError] = useState<string | null>(null);
  const [renameTarget, setRenameTarget] = useState<string | null>(null);
  const [renameError, setRenameError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<TimelineSegment | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const listRef = useRef<HTMLDivElement | null>(null);

  const searchQuery = citationTarget && search.citationRequest !== citationTarget.request ? "" : search.value;
  const query = foldText(searchQuery.trim());
  const groups = useMemo(() => groupTranscriptSegments(segments), [segments]);
  const filteredGroups = useMemo(
    () => query ? groups.filter((group) => foldText(displaySpeaker(group.speaker)).includes(query)
      || foldText(group.speaker).includes(query)
      || foldText(group.segments.map((segment) => segment.content).join(" ")).includes(query)) : groups,
    [groups, query]
  );
  const matchIds = useMemo(
    () => query
      ? filteredGroups.flatMap((group) => group.segments)
        .filter((segment) => foldText(segment.content).includes(query) || foldText(displaySpeaker(segment.speaker_label)).includes(query))
        .map((segment) => segment.id)
      : [],
    [filteredGroups, query]
  );
  const [matchCursor, setMatchCursor] = useState(0);
  const activeMatch = matchIds.length === 0 ? 0 : Math.min(matchCursor, matchIds.length - 1);

  const jumpToMatch = (step: 1 | -1): void => {
    if (matchIds.length === 0) return;
    const next = (activeMatch + step + matchIds.length) % matchIds.length;
    setMatchCursor(next);
    listRef.current
      ?.querySelector(`[data-segment-id="${CSS.escape(matchIds[next])}"]`)
      ?.scrollIntoView({ behavior: "smooth", block: "center" });
  };

  const firstActiveId =
    segments.find((segment) => currentTime >= segment.start_time && currentTime <= segment.end_time)?.id ??
    null;
  const citedSegment = citationTarget
    ? (citationTarget.citation.segment_id
      ? segments.find((segment) => segment.id === citationTarget.citation.segment_id)
      : segments.find((segment) => citationTarget.citation.start_time >= segment.start_time
        && citationTarget.citation.start_time < segment.end_time))
    : undefined;

  // Scroll only when the active segment changes, not on every playback tick.
  useEffect(() => {
    if (!autoScroll || !firstActiveId) return;
    listRef.current
      ?.querySelector('[data-active="true"]')
      ?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [firstActiveId, autoScroll]);

  useEffect(() => {
    if (!citationTarget || !citedSegment) return;
    const target = Array.from(listRef.current?.querySelectorAll<HTMLElement>("[data-segment-id]") ?? [])
      .find((row) => row.dataset.segmentId === citedSegment.id);
    target?.scrollIntoView({ behavior: "smooth", block: "center" });
    target?.focus({ preventScroll: true });
  }, [citationTarget, citedSegment, query]);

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

  const handleDelete = useStableCallback((segmentId: string): void => {
    setDeleteTarget(segments.find((segment) => segment.id === segmentId) ?? null);
  });

  const confirmDelete = async (): Promise<void> => {
    if (!onDeleteSegment || !deleteTarget) return;
    setActionError(null);
    setIsDeleting(true);
    try {
      await onDeleteSegment(deleteTarget.id);
    } catch (error: unknown) {
      setActionError(getErrorMessage(error, "Không thể xóa đoạn phiên âm."));
    } finally {
      setIsDeleting(false);
      setDeleteTarget(null);
    }
  };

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
            onChange={(e) => {
              setMatchCursor(0);
              setSearch({ value: e.target.value, citationRequest: citationTarget?.request ?? 0 });
            }}
            onKeyDown={(e) => {
              if (e.key !== "Enter") return;
              e.preventDefault();
              jumpToMatch(e.shiftKey ? -1 : 1);
            }}
            aria-label="Tìm trong phiên âm"
            placeholder="Tìm kiếm nội dung hoặc người nói..."
            className="h-9"
          />
        </div>
        {query && (
          <span aria-live="polite" className="whitespace-nowrap text-[13px] tabular-nums text-ink-muted">
            {matchIds.length === 0 ? "0/0" : `${activeMatch + 1}/${matchIds.length}`}
          </span>
        )}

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

      {citationTarget && !citedSegment && (
        <Alert className="mx-4 mt-3">Không tìm thấy đoạn trích dẫn trong phiên âm hiện tại.</Alert>
      )}

      <div ref={listRef} className="flex-1 space-y-1 overflow-y-auto p-3">
        {filteredGroups.length === 0 ? (
          <div className="py-12 text-center text-sm text-ink-muted">Không có đoạn phù hợp</div>
        ) : (
          filteredGroups.map((group) => group.segments.length === 1 ? (
            <SegmentRow key={group.segments[0].id} segment={group.segments[0]}
              isActive={currentTime >= group.start && currentTime <= group.end}
              isCited={group.segments[0].id === citedSegment?.id} highlight={searchQuery} readOnly={readOnly}
              canDelete={onDeleteSegment !== undefined} onSeek={handleSeek}
              onRename={handleOpenRename} onSave={handleSave} onDelete={handleDelete} />
          ) : (
            <GroupRow key={group.segments[0].id} group={group} activeId={firstActiveId}
              citedId={citedSegment?.id} highlight={searchQuery} readOnly={readOnly} canDelete={onDeleteSegment !== undefined}
              onSeek={handleSeek} onRename={handleOpenRename} onSave={handleSave} onDelete={handleDelete} />
          ))
        )}
      </div>

      {deleteTarget && (
        <ConfirmDialog
          title="Xóa đoạn phiên âm"
          description={
            <>
              <p>
                Đoạn của <strong className="text-ink">{displaySpeaker(deleteTarget.speaker_label)}</strong> lúc{" "}
                {formatDuration(deleteTarget.start_time)} sẽ bị xóa khỏi phiên âm:
              </p>
              <blockquote className="mt-2 line-clamp-3 border-l-2 border-line pl-3 italic">{deleteTarget.content}</blockquote>
              <p className="mt-2">Thao tác này xóa đoạn khỏi phiên âm và không thể hoàn tác.</p>
            </>
          }
          confirmLabel="Xóa đoạn"
          isBusy={isDeleting}
          onConfirm={() => void confirmDelete()}
          onCancel={() => setDeleteTarget(null)}
        />
      )}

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
