"use client";

import React, { memo, useEffect, useMemo, useRef, useState } from "react";
import { ArrowDownCircle, Check, ChevronLeft, ChevronRight, Edit2, LocateFixed, Play, Search, Trash2, X } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { Input, TextArea } from "@/components/ui/Field";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { useFollowScroll } from "@/hooks/useFollowScroll";
import { useStableCallback } from "@/hooks/useStableCallback";
import { getErrorMessage } from "@/lib/api";
import { displaySpeaker } from "@/lib/speaker-label";
import { speakerRef, type SpeakerRef } from "@/lib/speaker-key";
import { FALLBACK_TONE, type SpeakerTone } from "@/lib/speaker-colors";
import { findMatches, foldText } from "@/lib/text-fold";
import { groupTranscriptSegments, type TranscriptGroup } from "@/lib/transcript-groups";
import {
  activeSentenceIndex,
  findPlayingSegment,
  segmentProgress,
  splitSentences,
} from "@/lib/transcript-playback";
import { MAX_SELECTED_SEGMENTS, selectionState } from "@/lib/segment-selection";
import { clampPage, pageCountFor, pageOfIndex, pageSlice, TRANSCRIPT_PAGE_SIZE } from "@/lib/transcript-pages";
import { cn, formatDuration } from "@/lib/utils";
import type { Citation } from "@/types/api";
import { SegmentSelectToggle } from "./SegmentSelectToggle";
import type { TimelineSegment } from "./SpeakerTimeline";

interface TranscriptFeedProps {
  segments: TimelineSegment[];
  currentTime: number;
  /** Colour of each speaker identity (``speakerKey``); a missing one falls back to the first colour. */
  speakerTones: ReadonlyMap<string, SpeakerTone>;
  /** Whether audio is playing; starting playback makes the list follow it again. */
  isPlaying?: boolean;
  citationTarget?: { citation: Citation; request: number } | null;
  /** Segments added to the assistant's context. */
  selectedIds?: ReadonlySet<string>;
  /** Toggle a group of segments (one row, or every fragment of a merged turn) in the selection. */
  onToggleSelect?: (ids: string[]) => void;
  /** Add all the listed segments to the selection. */
  onSelectAll?: (ids: string[]) => void;
  onClearSelection?: () => void;
  onSegmentClick: (segment: TimelineSegment) => void;
  onUpdateContent?: (segmentId: string, newContent: string) => Promise<void>;
  onRenameSpeaker?: (speaker: SpeakerRef, newLabel: string) => Promise<void>;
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

/**
 * Text of the fragment being played: spoken sentences turn dark, the one being said is marked.
 *
 * @param props - The fragment text, the playback position inside it (0 to 1) and the search query.
 * @returns The text split into sentences.
 */
function PlayingText({ text, progress, query }: { text: string; progress: number; query: string }) {
  const sentences = useMemo(() => splitSentences(text), [text]);
  const current = activeSentenceIndex(sentences, progress);
  return (
    <>
      {sentences.map((sentence, index) => (
        <span
          key={index}
          data-playing-sentence={index === current || undefined}
          className={cn(
            "rounded-sm transition-colors duration-150",
            index === current ? "bg-brand-light text-ink" : index < current ? "text-ink" : "text-ink-soft"
          )}
        >
          <Highlighted text={sentence} query={query} />
        </span>
      ))}
    </>
  );
}

/** Round colour marker and speaker name, the same pair that heads every entry. */
function SpeakerName({ label, tone, query }: { label: string; tone: SpeakerTone; query: string }) {
  return (
    <>
      <span aria-hidden="true" className={cn("h-2.5 w-2.5 shrink-0 rounded-full", tone.dot)} />
      <span className="truncate text-[13px] font-semibold text-ink">
        <Highlighted text={displaySpeaker(label)} query={query} />
      </span>
    </>
  );
}

interface SegmentRowProps {
  segment: TimelineSegment;
  tone: SpeakerTone;
  isActive: boolean;
  /** Playback position while this fragment is the current one, otherwise ``null``. */
  playhead: number | null;
  readOnly: boolean;
  canDelete: boolean;
  isCited: boolean;
  selected: boolean;
  highlight: string;
  onToggleSelect?: (ids: string[]) => void;
  onSeek: (segment: TimelineSegment) => void;
  onRename: (speaker: SpeakerRef) => void;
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
  tone,
  isActive,
  playhead,
  readOnly,
  canDelete,
  isCited,
  selected,
  highlight,
  onToggleSelect,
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
      data-selected={selected || undefined}
      tabIndex={-1}
      className={cn(
        "row-auto group rounded-md border-l-2 px-3 py-2 transition-colors",
        isCited
          ? "border-transparent bg-brand-light ring-2 ring-brand/30"
          : isActive
            ? "border-brand bg-brand-light/50"
            : "border-transparent hover:bg-[#f4f8fc]",
        selected && !isCited && "ring-1 ring-brand/40"
      )}
    >
      <div className="mb-1 flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <button
            type="button"
            onClick={() => !readOnly && onRename(speakerRef(segment))}
            title="Bấm để đổi tên người nói"
            className="flex min-h-6 min-w-0 items-center gap-1.5 rounded-md text-left transition-colors hover:text-brand"
          >
            <SpeakerName label={segment.speaker_label} tone={tone} query={highlight} />
          </button>

          <span aria-hidden="true" className="h-3 w-px shrink-0 bg-line-strong" />

          <button
            type="button"
            onClick={() => onSeek(segment)}
            aria-label={`Phát đoạn từ ${formatDuration(segment.start_time)} - ${formatDuration(segment.end_time)}`}
            className="flex min-h-6 items-center gap-1 whitespace-nowrap font-mono text-[11px] font-medium tabular-nums text-ink-muted transition-colors hover:text-brand"
          >
            <Play aria-hidden="true" className="h-2.5 w-2.5 fill-current" />
            <span>
              {formatDuration(segment.start_time)}
            </span>
          </button>
          {onToggleSelect && (
            <SegmentSelectToggle
              selected={selected}
              label={`đoạn lúc ${formatDuration(segment.start_time)}`}
              onToggle={() => onToggleSelect([segment.id])}
            />
          )}
        </div>

        {!readOnly && (
          <div className="flex items-center gap-0.5 opacity-0 transition-opacity focus-within:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-70">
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
          {playhead !== null ? (
            <PlayingText text={segment.content} progress={segmentProgress(segment, playhead)} query={highlight} />
          ) : (
            <Highlighted text={segment.content} query={highlight} />
          )}
        </p>
      )}
    </div>
  );
});

interface GroupRowProps
  extends Omit<SegmentRowProps, "segment" | "isActive" | "isCited" | "highlight" | "playhead" | "selected"> {
  highlight: string;
  selectedIds: ReadonlySet<string>;
  group: TranscriptGroup<TimelineSegment>;
  /** Id of the fragment being played when it belongs to this turn, otherwise ``null``. */
  activeId: string | null;
  playhead: number | null;
  citedId?: string;
}

/** Show adjacent fragments as one turn while retaining fragment-level actions and IDs. */
const GroupRow = memo(function GroupRow({
  group, tone, activeId, playhead, citedId, highlight, selectedIds, readOnly, canDelete, onToggleSelect, onSeek, onRename, onSave, onDelete,
}: GroupRowProps) {
  const [showSegments, setShowSegments] = useState(false);
  const isTurnActive = activeId !== null;
  const turnIds = group.segments.map((segment) => segment.id);
  const turnSelected = turnIds.every((id) => selectedIds.has(id));
  return (
    <div
      className={cn(
        "group rounded-md border-l-2 px-3 py-2 transition-colors",
        isTurnActive ? "border-brand bg-brand-light/50" : "border-transparent hover:bg-[#f4f8fc]",
        turnSelected && "ring-1 ring-brand/40"
      )}
      data-transcript-group
      data-selected={turnSelected || undefined}
    >
      <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <button
            type="button"
            onClick={() => !readOnly && onRename({ key: group.key, label: group.speaker })}
            className="flex min-h-6 min-w-0 items-center gap-1.5 rounded-md text-left transition-colors hover:text-brand"
            title={readOnly ? displaySpeaker(group.speaker) : "Bấm để đổi tên người nói"}
          >
            <SpeakerName label={group.speaker} tone={tone} query={highlight} />
          </button>
          <span aria-hidden="true" className="h-3 w-px shrink-0 bg-line-strong" />
          <button
            type="button"
            onClick={() => onSeek(group.segments[0])}
            aria-label={`Phát từ ${formatDuration(group.start)} - ${formatDuration(group.end)}`}
            className="flex min-h-6 items-center gap-1 whitespace-nowrap font-mono text-[11px] font-medium tabular-nums text-ink-muted transition-colors hover:text-brand"
          >
            <Play aria-hidden="true" className="h-2.5 w-2.5 fill-current" />
            {formatDuration(group.start)}
          </button>
          {onToggleSelect && (
            <SegmentSelectToggle
              selected={turnSelected}
              label={`lượt nói lúc ${formatDuration(group.start)}`}
              onToggle={() => onToggleSelect(turnIds)}
            />
          )}
        </div>
        {!readOnly && (
          <button
            type="button"
            onClick={() => setShowSegments((value) => !value)}
            aria-expanded={showSegments}
            className="inline-flex min-h-6 items-center text-xs font-medium text-ink-muted underline underline-offset-2 opacity-0 transition-opacity hover:text-ink focus-visible:opacity-100 aria-expanded:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100"
          >
            {showSegments ? "Đóng chỉnh sửa" : "Sửa từng đoạn"}
          </button>
        )}
      </div>
      <p className="text-sm leading-relaxed text-ink-soft">
        {group.segments.map((segment, index) => {
          const isPlaying = segment.id === activeId;
          return (
            <React.Fragment key={segment.id}>
              {index > 0 && " "}
              <span
                data-segment-id={segment.id}
                data-active={isPlaying}
                data-citation-target={segment.id === citedId || undefined}
                tabIndex={-1}
                onDoubleClick={() => onSeek(segment)}
                title={`Nhấp đúp để phát từ ${formatDuration(segment.start_time)}`}
                className={cn(
                  "rounded-sm transition-colors",
                  segment.id === citedId && "bg-brand-light ring-2 ring-brand/30"
                )}
              >
                {isPlaying && playhead !== null ? (
                  <PlayingText text={segment.content} progress={segmentProgress(segment, playhead)} query={highlight} />
                ) : (
                  <Highlighted text={segment.content} query={highlight} />
                )}
              </span>
            </React.Fragment>
          );
        })}
      </p>
      {showSegments && (
        <div className="mt-2 border-l border-line pl-2">
          {group.segments.map((segment) => (
            <SegmentRow
              key={segment.id}
              segment={segment}
              tone={tone}
              isActive={segment.id === activeId}
              playhead={segment.id === activeId ? playhead : null}
              isCited={segment.id === citedId}
              selected={selectedIds.has(segment.id)}
              highlight={highlight}
              readOnly={readOnly}
              canDelete={canDelete}
              onToggleSelect={onToggleSelect}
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

const NO_SELECTION: ReadonlySet<string> = new Set();

interface TranscriptPagerProps {
  page: number;
  pageCount: number;
  total: number;
  onPageChange: (page: number) => void;
}

/** Previous / next pager under the transcript with the range of turns on screen. */
function TranscriptPager({ page, pageCount, total, onPageChange }: TranscriptPagerProps) {
  const first = (page - 1) * TRANSCRIPT_PAGE_SIZE + 1;
  const last = Math.min(page * TRANSCRIPT_PAGE_SIZE, total);
  return (
    <nav aria-label="Phân trang phiên âm" className="flex items-center justify-between gap-3 border-t border-line px-4 py-2 text-xs text-ink-soft">
      <span className="tabular-nums text-ink-muted">
        Lượt nói {first}-{last} / {total}
      </span>
      <div className="flex items-center gap-1.5">
        <Button size="sm" disabled={page <= 1} onClick={() => onPageChange(page - 1)} aria-label="Trang trước">
          <ChevronLeft aria-hidden="true" className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Trước</span>
        </Button>
        <span aria-live="polite" aria-current="page" data-testid="transcript-page" className="min-w-16 text-center font-medium tabular-nums text-ink">
          Trang {page}/{pageCount}
        </span>
        <Button size="sm" disabled={page >= pageCount} onClick={() => onPageChange(page + 1)} aria-label="Trang sau">
          <span className="hidden sm:inline">Sau</span>
          <ChevronRight aria-hidden="true" className="h-3.5 w-3.5" />
        </Button>
      </div>
    </nav>
  );
}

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
      title="Đổi tên người nói"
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
          placeholder="Ví dụ: giám đốc An"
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
            Cập nhật
          </Button>
        </ModalActions>
      </form>
    </Modal>
  );
}

interface SelectionBarProps {
  ids: string[];
  selectedIds: ReadonlySet<string>;
  searching: boolean;
  onSelectAll: (ids: string[]) => void;
  onClear: () => void;
}

/** Select-all checkbox and the selection count shown above the transcript. */
function SelectionBar({ ids, selectedIds, searching, onSelectAll, onClear }: SelectionBarProps) {
  const state = selectionState(selectedIds, ids);
  const checkboxRef = useRef<HTMLInputElement>(null);
  const capped = ids.length > MAX_SELECTED_SEGMENTS;

  useEffect(() => {
    if (checkboxRef.current) checkboxRef.current.indeterminate = state === "some";
  }, [state]);

  return (
    <div className="flex min-h-9 items-center justify-between gap-3 border-b border-line bg-surface/60 px-4 py-1.5 text-xs text-ink-soft">
      <label className="flex cursor-pointer items-center gap-2">
        <input
          ref={checkboxRef}
          type="checkbox"
          data-testid="select-all"
          checked={state === "all"}
          disabled={ids.length === 0}
          onChange={() => (state === "all" ? onClear() : onSelectAll(ids))}
          className="h-3.5 w-3.5 cursor-pointer accent-[#0069a8]"
        />
        <span>{searching ? "Chọn tất cả kết quả" : "Chọn tất cả"}</span>
        {capped && <span className="text-ink-muted">(tối đa {MAX_SELECTED_SEGMENTS} đoạn)</span>}
      </label>
      <span className="flex items-center gap-2" aria-live="polite">
        <span data-testid="selected-count">Đã chọn {selectedIds.size} đoạn</span>
        <button type="button" onClick={onClear} className="font-medium text-brand underline underline-offset-2 hover:text-ink">
          Bỏ chọn
        </button>
      </span>
    </div>
  );
}

/**
 * Searchable, editable transcript that follows the audio playback.
 *
 * While audio plays the fragment being spoken is marked (down to the sentence) and kept in view.
 * The list stops following the moment the reader scrolls by hand, and offers a one-click way back;
 * pressing play, clicking a timestamp or the auto-scroll button makes it follow again.
 *
 * @param props - Segments, playback position and the edit callbacks; ``readOnly`` hides edits.
 * @returns The transcript card.
 */
export function TranscriptFeed({
  segments,
  currentTime,
  speakerTones,
  isPlaying = false,
  citationTarget = null,
  selectedIds = NO_SELECTION,
  onToggleSelect,
  onSelectAll,
  onClearSelection,
  onSegmentClick,
  onUpdateContent,
  onRenameSpeaker,
  onDeleteSegment,
  readOnly = false,
}: TranscriptFeedProps) {
  const [search, setSearch] = useState({ value: "", citationRequest: 0 });
  const [actionError, setActionError] = useState<string | null>(null);
  const [renameTarget, setRenameTarget] = useState<SpeakerRef | null>(null);
  const [renameError, setRenameError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<TimelineSegment | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [wasPlaying, setWasPlaying] = useState(isPlaying);
  const [page, setPage] = useState(1);
  const [jumpTick, setJumpTick] = useState(0);
  const pendingScrollId = useRef<string | null>(null);
  const handledCitation = useRef(0);
  const { containerRef: listRef, follow, setFollow, userScrollProps, keepInView } = useFollowScroll();

  // Pressing play means "show me what is being said now", even after the reader scrolled away.
  if (wasPlaying !== isPlaying) {
    setWasPlaying(isPlaying);
    if (isPlaying) setFollow(true);
  }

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

  const pageCount = pageCountFor(filteredGroups.length);
  const currentPage = clampPage(page, pageCount);
  const pagedGroups = useMemo(() => pageSlice(filteredGroups, currentPage), [filteredGroups, currentPage]);
  const groupIndexBySegment = useMemo(() => {
    const index = new Map<string, number>();
    filteredGroups.forEach((group, position) => group.segments.forEach((segment) => index.set(segment.id, position)));
    return index;
  }, [filteredGroups]);

  const goToPage = (target: number): void => {
    setPage(clampPage(target, pageCount));
    setFollow(false);
    listRef.current?.scrollTo({ top: 0 });
  };

  const jumpToMatch = (step: 1 | -1): void => {
    if (matchIds.length === 0) return;
    const next = (activeMatch + step + matchIds.length) % matchIds.length;
    const position = groupIndexBySegment.get(matchIds[next]);
    setMatchCursor(next);
    setFollow(false);
    if (position !== undefined) setPage(pageOfIndex(position));
    pendingScrollId.current = matchIds[next];
    setJumpTick((tick) => tick + 1);
  };

  const playing = useMemo(() => findPlayingSegment(segments, currentTime), [segments, currentTime]);
  const playingId = playing?.id ?? null;
  const citedSegment = citationTarget
    ? (citationTarget.citation.segment_id
      ? segments.find((segment) => segment.id === citationTarget.citation.segment_id)
      : segments.find((segment) => citationTarget.citation.start_time >= segment.start_time
        && citationTarget.citation.start_time < segment.end_time))
    : undefined;

  // While following, show the page that holds the fragment being spoken. Adjusting state during
  // render (rather than in an effect) avoids painting the wrong page for one frame.
  const followedId = follow ? playingId : null;
  const [syncedFollowId, setSyncedFollowId] = useState<string | null>(null);
  if (followedId !== syncedFollowId) {
    setSyncedFollowId(followedId);
    const position = followedId === null ? undefined : groupIndexBySegment.get(followedId);
    if (position !== undefined) setPage(pageOfIndex(position));
  }

  // A citation moves the transcript to the page of the cited fragment.
  const [syncedCitation, setSyncedCitation] = useState(0);
  if (citationTarget && citedSegment && syncedCitation !== citationTarget.request) {
    setSyncedCitation(citationTarget.request);
    const position = groupIndexBySegment.get(citedSegment.id);
    if (position !== undefined) setPage(pageOfIndex(position));
  }

  const scrollToPlaying = (): void => {
    const target = listRef.current?.querySelector<HTMLElement>('[data-active="true"]');
    if (target) keepInView(target);
  };

  // Follow only when the current fragment (or the page it is on) changes, not on every playback tick.
  useEffect(() => {
    if (!follow || !playingId) return;
    const target = listRef.current?.querySelector<HTMLElement>('[data-active="true"]');
    if (target) keepInView(target);
  }, [follow, playingId, currentPage, keepInView, listRef]);

  // A search jump may have changed the page first; scroll once the target row exists.
  useEffect(() => {
    const id = pendingScrollId.current;
    if (!id) return;
    const target = listRef.current?.querySelector(`[data-segment-id="${CSS.escape(id)}"]`);
    if (!target) return;
    pendingScrollId.current = null;
    target.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [jumpTick, currentPage, listRef]);

  // Scroll to the cited row once per citation, after its page is on screen.
  useEffect(() => {
    if (!citationTarget || !citedSegment || handledCitation.current === citationTarget.request) return;
    const target = Array.from(listRef.current?.querySelectorAll<HTMLElement>("[data-segment-id]") ?? [])
      .find((row) => row.dataset.segmentId === citedSegment.id);
    if (!target) return;
    handledCitation.current = citationTarget.request;
    target.scrollIntoView({ behavior: "smooth", block: "center" });
    target.focus({ preventScroll: true });
  }, [citationTarget, citedSegment, query, currentPage, listRef]);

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

  const handleOpenRename = useStableCallback((speaker: SpeakerRef): void => {
    setRenameError(null);
    setRenameTarget(speaker);
  });

  const handleSeek = useStableCallback((segment: TimelineSegment): void => {
    setFollow(true);
    onSegmentClick(segment);
  });

  const handleFollowToggle = (): void => {
    const next = !follow;
    setFollow(next);
    if (next) scrollToPlaying();
  };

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

  const visibleIds = useMemo(
    () => filteredGroups.flatMap((group) => group.segments.map((segment) => segment.id)),
    [filteredGroups]
  );
  const toneOf = (key: string): SpeakerTone => speakerTones.get(key) ?? FALLBACK_TONE;
  const showBackToPlaying = !follow && playingId !== null;

  return (
    <Card padded={false} className="flex h-full max-h-[700px] flex-col lg:max-h-none overflow-hidden rounded-xl">
      <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
        <div className="max-w-sm flex-1">
          <Input
            type="text"
            leadingIcon={Search}
            value={searchQuery}
            onChange={(e) => {
              setMatchCursor(0);
              setPage(1);
              setSearch({ value: e.target.value, citationRequest: citationTarget?.request ?? 0 });
            }}
            onKeyDown={(e) => {
              if (e.key !== "Enter") return;
              e.preventDefault();
              jumpToMatch(e.shiftKey ? -1 : 1);
            }}
            aria-label="Tìm trong phiên âm"
            placeholder="Tìm nội dung hoặc người nói"
            className="h-9"
          />
        </div>
        {query && (
          <span aria-live="polite" className="whitespace-nowrap text-[13px] tabular-nums text-ink-muted">
            {matchIds.length === 0 ? "0/0" : `${activeMatch + 1}/${matchIds.length}`}
          </span>
        )}

        <Button
          variant="ghost"
          size="icon-sm"
          aria-pressed={follow}
          aria-label="Cuộn theo tiếng"
          onClick={handleFollowToggle}
          title={follow ? "Đang cuộn theo tiếng" : "Cuộn theo tiếng"}
          className={follow ? "text-brand" : "text-ink-muted"}
        >
          <ArrowDownCircle aria-hidden="true" className="h-4 w-4" />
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

      {selectedIds.size > 0 && onToggleSelect && onSelectAll && onClearSelection && (
        <SelectionBar
          ids={visibleIds}
          selectedIds={selectedIds}
          searching={query !== ""}
          onSelectAll={onSelectAll}
          onClear={onClearSelection}
        />
      )}

      <div className="relative min-h-0 flex-1">
        <div
          ref={listRef}
          data-testid="transcript-list"
          {...userScrollProps}
          className="h-full space-y-0.5 overflow-y-auto p-3"
        >
          {filteredGroups.length === 0 ? (
            <div className="py-12 text-center text-sm text-ink-muted">{query ? "Không có đoạn phù hợp" : "Chưa có transcript"}</div>
          ) : (
            pagedGroups.map((group) => {
              const turnActiveId = group.segments.some((segment) => segment.id === playingId) ? playingId : null;
              const playhead = turnActiveId !== null ? currentTime : null;
              return group.segments.length === 1 ? (
                <SegmentRow key={group.segments[0].id} segment={group.segments[0]}
                  tone={toneOf(group.key)}
                  isActive={turnActiveId !== null} playhead={playhead}
                  isCited={group.segments[0].id === citedSegment?.id} highlight={searchQuery} readOnly={readOnly}
                  selected={selectedIds.has(group.segments[0].id)} onToggleSelect={onToggleSelect}
                  canDelete={onDeleteSegment !== undefined} onSeek={handleSeek}
                  onRename={handleOpenRename} onSave={handleSave} onDelete={handleDelete} />
              ) : (
                <GroupRow key={group.segments[0].id} group={group} tone={toneOf(group.key)}
                  activeId={turnActiveId} playhead={playhead}
                  citedId={citedSegment?.id} highlight={searchQuery} readOnly={readOnly} canDelete={onDeleteSegment !== undefined}
                  selectedIds={selectedIds} onToggleSelect={onToggleSelect}
                  onSeek={handleSeek} onRename={handleOpenRename} onSave={handleSave} onDelete={handleDelete} />
              );
            })
          )}
        </div>

        {showBackToPlaying && (
          <div className="pointer-events-none absolute inset-x-0 top-3 flex justify-center">
            <Button
              size="sm"
              className="pointer-events-auto shadow-float"
              data-testid="follow-playback"
              onClick={() => {
                setFollow(true);
                scrollToPlaying();
              }}
            >
              <LocateFixed aria-hidden="true" className="h-3.5 w-3.5" />
              <span>Về đoạn đang phát</span>
            </Button>
          </div>
        )}
      </div>

      {pageCount > 1 && (
        <TranscriptPager page={currentPage} pageCount={pageCount} total={filteredGroups.length} onPageChange={goToPage} />
      )}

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
          speaker={renameTarget.label}
          error={renameError}
          onSubmit={(name) => void handleConfirmRename(name)}
          onClose={() => setRenameTarget(null)}
        />
      )}
    </Card>
  );
}
