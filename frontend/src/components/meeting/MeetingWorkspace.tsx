"use client";

import React, { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { History, PanelRightClose, PanelRightOpen, RefreshCw } from "lucide-react";
import { LiveTranscriptPanel } from "@/components/live/LiveTranscriptPanel";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import type { Segment } from "@/components/ui/SegmentedControl";
import { TabBar } from "@/components/ui/TabBar";
import { cn, formatDuration } from "@/lib/utils";
import { useStableCallback } from "@/hooks/useStableCallback";
import { ResizeHandle } from "@/components/ui/ResizeHandle";
import { useAssistantPanelLayout } from "@/hooks/useAssistantPanelLayout";
import { useAudioStreamUrl } from "@/hooks/useAudioStreamUrl";
import { useElementSize } from "@/hooks/useElementSize";
import { useResizableSize } from "@/hooks/useResizableSize";
import { useViewportFillHeight } from "@/hooks/useViewportFillHeight";
import type { MeetingEventsState } from "@/hooks/useMeetingEvents";
import { EMPTY_SEGMENTS, useTranscript } from "@/hooks/useTranscript";
import { useTranscriptOperations } from "@/hooks/useTranscriptOperations";
import { getErrorMessage } from "@/lib/api";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { useAuth } from "@/lib/auth-context";
import type { AssistantUiContext, Citation, Meeting } from "@/types/api";
import { ArtifactsPanel } from "./ArtifactsPanel";
import { AssistantPane, type AssistantContextItem } from "./AssistantPane";
import { displaySpeaker } from "@/lib/speaker-label";
import { buildSpeakerTones } from "@/lib/speaker-colors";
import type { SpeakerRef } from "@/lib/speaker-key";
import { computeMaxSize } from "@/lib/panel-size";
import { citationHref, parseMeetingTarget } from "@/lib/deep-links";
import { pruneSelection, selectSegments, toggleSegments } from "@/lib/segment-selection";
import { findPlayingSegment } from "@/lib/transcript-playback";
import { ChangeHistoryDrawer } from "./ChangeHistoryDrawer";
import { MeetingDetailsPanel } from "./MeetingDetailsPanel";
import { MeetingHeader } from "./MeetingHeader";
import { SpeakerTimeline, SpeakerTimelineHandle, type TimelineSegment } from "./SpeakerTimeline";
import { SummaryPanel } from "./SummaryPanel";
import { TranscriptFeed } from "./TranscriptFeed";

type WorkspaceTab = "details" | "summary" | "chat" | "docs";

interface MeetingWorkspaceProps {
  meeting: Meeting;
  streamed?: MeetingEventsState;
}

const NO_STREAMED: MeetingEventsState = { connected: false, draft: [], final: [] };

const HANDLE_PX = 20;
const MIN_TRANSCRIPT_WIDTH = 360;
const MIN_PANELS_HEIGHT = 240;
const MIN_WORKSPACE_HEIGHT = 512;
const WORKSPACE_BOTTOM_MARGIN = 16;
const PLAYER_MIN_HEIGHT = 148;
const PLAYER_MAX_HEIGHT = 560;
const PLAYER_DEFAULT_HEIGHT = 300;
const PLAYER_HEIGHT_KEY = "meeting_player_height";

const TABS: readonly Segment<WorkspaceTab>[] = [
  { key: "details", label: "Chi Tiết" },
  { key: "summary", label: "Tóm Tắt & Việc Cần Làm" },
  { key: "chat", label: "Trợ Lý" },
  { key: "docs", label: "Tài Liệu" },
];

/**
 * The side panels are memoised: the playback position changes several times per second and
 * must not re-render the summary, the chat or the documents.
 */
const MemoSummaryPanel = memo(SummaryPanel);
const MemoAssistantPane = memo(AssistantPane);
const MemoArtifactsPanel = memo(ArtifactsPanel);

/** Short label of a segment for the assistant's context chips, e.g. "Người nói 1 01:09". */
function segmentContextLabel(segment: TimelineSegment): string {
  return `${(segment.speaker_label && displaySpeaker(segment.speaker_label)) || "Đoạn"} ${formatDuration(segment.start_time)}`;
}

/**
 * Playback timeline, transcript editor and the summary or chat side panel.
 *
 * Owns the playback position shared by the timeline, the transcript and the
 * chat citations.
 *
 * While the meeting is recorded or processed the transcript comes from the event stream: the draft
 * text without speakers first, then the official segments as soon as they exist, read-only until
 * the transcript is loaded the usual way.
 *
 * @param props - The meeting being worked on and the segments streamed so far.
 * @returns The workspace layout.
 */
export function MeetingWorkspace({ meeting, streamed = NO_STREAMED }: MeetingWorkspaceProps) {
  const timelineRef = useRef<SpeakerTimelineHandle | null>(null);
  const { locale } = useI18n();
  const [turnFilter, setTurnFilter] = useState("");
  const [currentTime, setCurrentTime] = useState(0);
  const searchParams = useSearchParams();
  const taskId = parseMeetingTarget(searchParams).taskId;
  const [activeTab, setActiveTab] = useState<WorkspaceTab>(taskId ? "summary" : "details");
  const [lastTaskId, setLastTaskId] = useState(taskId);
  if (lastTaskId !== taskId) {
    setLastTaskId(taskId);
    if (taskId) setActiveTab("summary");
  }
  const [isPlaying, setIsPlaying] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [tracksOpen, setTracksOpen] = useState(true);
  const { ref: workspaceRef, height: workspaceHeight } = useViewportFillHeight<HTMLDivElement>({
    bottomMargin: WORKSPACE_BOTTOM_MARGIN,
    minHeight: MIN_WORKSPACE_HEIGHT,
  });
  const { ref: panelsRef, size: panelsSize } = useElementSize<HTMLDivElement>();
  const {
    isOpen: isPanelOpen,
    width: panelWidth,
    limits: panelLimits,
    toggle: togglePanel,
    setWidth: setPanelWidth,
    resetWidth: resetPanelWidth,
  } = useAssistantPanelLayout(computeMaxSize(panelsSize.width, MIN_TRANSCRIPT_WIDTH + HANDLE_PX, Infinity));
  const playerLimits = {
    min: PLAYER_MIN_HEIGHT,
    max: computeMaxSize(workspaceHeight ?? 0, MIN_PANELS_HEIGHT + HANDLE_PX, PLAYER_MAX_HEIGHT),
  };
  const {
    size: playerHeight,
    setSize: setPlayerHeight,
    reset: resetPlayerHeight,
  } = useResizableSize({
    storageKey: PLAYER_HEIGHT_KEY,
    defaultSize: PLAYER_DEFAULT_HEIGHT,
    limits: playerLimits,
  });
  const [selectedIds, setSelectedIds] = useState<readonly string[]>([]);
  const [citationTarget, setCitationTarget] = useState<{ citation: Citation; request: number } | null>(null);

  const transcript = useTranscript(meeting.id);
  const { updateSegment, renameSpeakerLabel, deleteSegments } =
    useTranscriptOperations(meeting.id);
  const audio = useAudioStreamUrl(meeting.id, meeting.status === "ready");
  const loadedSegments = transcript.data ?? EMPTY_SEGMENTS;
  const streamedFinal = useMemo<TimelineSegment[]>(
    () =>
      streamed.final.map((segment) => ({
        id: segment.id,
        sequence_order: segment.order,
        speaker_label: segment.speaker ?? "",
        start_time: segment.start,
        end_time: segment.end,
        content: segment.text,
      })),
    [streamed.final]
  );
  const useStreamedFinal = loadedSegments.length === 0 && streamedFinal.length > 0;
  const segments: TimelineSegment[] = useStreamedFinal ? streamedFinal : loadedSegments;
  const visibleSegments = useMemo(
    () => turnFilter ? segments.filter((segment) => segment.turn_id === turnFilter) : segments,
    [segments, turnFilter],
  );
  const speakerTones = useMemo(() => buildSpeakerTones(segments), [segments]);
  const handlePlayingChange = useCallback((playing: boolean): void => setIsPlaying(playing), []);
  const draftLines = useMemo(
    () => streamed.draft.map((segment) => ({ start: segment.start, end: segment.end, text: segment.text })),
    [streamed.draft]
  );
  const showDraft = segments.length === 0 && (meeting.status === "recording" || draftLines.length > 0);
  const { user } = useAuth();
  const canEdit = meeting.my_permission !== "view";
  const canManage = meeting.my_permission === "manage";
  const canSeeHistory = user !== null || canEdit;

  const handleSeek = useStableCallback((seconds: number): void => {
    timelineRef.current?.seekTo(seconds, { play: true });
    setCurrentTime(seconds);
  });

  const router = useRouter();

  const handleCitation = useStableCallback((citation: Citation): void => {
    if (citation.meeting_id && citation.meeting_id !== meeting.id) {
      const href = citationHref(citation);
      if (href) router.push(href);
      return;
    }
    const target = citation.segment_id
      ? segments.find((segment) => segment.id === citation.segment_id)
      : segments.find((segment) => citation.start_time >= segment.start_time && citation.start_time < segment.end_time);
    if (target) {
      if (turnFilter && target.turn_id !== turnFilter) setTurnFilter("");
      timelineRef.current?.seekTo(citation.start_time);
      setCurrentTime(citation.start_time);
    }
    setCitationTarget((previous) => ({ citation, request: (previous?.request ?? 0) + 1 }));
  });

  const deepLinkHandled = useRef<string | null>(null);
  useEffect(() => {
    const location = searchParams.toString();
    if (deepLinkHandled.current === location || segments.length === 0) return;
    deepLinkHandled.current = location;
    const target = parseMeetingTarget(searchParams);
    const rawOrder = searchParams.get("line");
    const linked = segments.find((segment) => target.segmentId
      ? segment.id === target.segmentId
      : rawOrder !== null && segment.sequence_order === Number(rawOrder));
    if (linked || target.time !== null) {
      handleCitation({ segment_id: linked?.id, start_time: target.time ?? linked?.start_time ?? 0 });
    }

  }, [searchParams, segments, handleCitation]);

  const existingIds = useMemo(() => new Set(segments.map((segment) => segment.id)), [segments]);
  const selectedList = useMemo(() => pruneSelection(selectedIds, existingIds), [selectedIds, existingIds]);
  const selectedSet = useMemo(() => new Set(selectedList), [selectedList]);
  const selection = useMemo<AssistantContextItem[]>(() => {
    const byId = new Map(segments.map((segment) => [segment.id, segment]));
    return selectedList.flatMap((id) => {
      const segment = byId.get(id);
      return segment ? [{ id, label: segmentContextLabel(segment) }] : [];
    });
  }, [segments, selectedList]);

  const playingSegment = findPlayingSegment(segments, currentTime) ?? undefined;
  const playingId = playingSegment?.id ?? null;
  const suggestion = useMemo<AssistantContextItem | null>(
    () => (playingSegment && !selectedSet.has(playingSegment.id)
      ? { id: playingSegment.id, label: segmentContextLabel(playingSegment) }
      : null),
    // The suggestion changes with the playing segment, not with every playback tick.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [playingId, selectedSet]
  );

  const handleToggleSelect = useStableCallback((ids: string[]): void =>
    setSelectedIds((current) => toggleSegments(current, ids)));
  const handleSelectAll = useStableCallback((ids: string[]): void =>
    setSelectedIds((current) => selectSegments(current, ids)));
  const handleClearSelection = useStableCallback((): void => setSelectedIds([]));
  const handleAddContext = useStableCallback((id: string): void =>
    setSelectedIds((current) => selectSegments(current, [id])));
  const handleRemoveContext = useStableCallback((id: string): void =>
    setSelectedIds((current) => current.filter((value) => value !== id)));

  // The assistant only sees what the user chose; the playing segment is a suggestion, not context.
  const getUiContext = useStableCallback((): AssistantUiContext => ({
    playing_segment_id: null,
    playing_time: null,
    selected_segment_ids: [...selectedList],
    active_tab: "chat",
  }));

  const handleUpdateSegment = async (
    segmentId: string,
    content: string
  ): Promise<void> => {
    await updateSegment.mutateAsync({ segmentId, content });
  };

  const handleRenameSpeaker = async (
    speaker: SpeakerRef,
    newLabel: string
  ): Promise<void> => {
    await renameSpeakerLabel.mutateAsync({
      speakerKey: speaker.key,
      oldLabel: speaker.label,
      newLabel,
    });
  };

  const handleDeleteSegment = async (segmentId: string): Promise<void> => {
    await deleteSegments.mutateAsync([segmentId]);
  };

  const panelToggle = (
    <Button
      size="icon-sm"
      onClick={togglePanel}
      aria-expanded={isPanelOpen}
      aria-label={isPanelOpen ? "Ẩn bảng trợ lý" : "Hiện bảng trợ lý"}
      title={isPanelOpen ? "Ẩn bảng trợ lý" : "Hiện bảng trợ lý"}
    >
      {isPanelOpen ? (
        <PanelRightClose aria-hidden="true" className="h-4 w-4" />
      ) : (
        <PanelRightOpen aria-hidden="true" className="h-4 w-4" />
      )}
    </Button>
  );

  return (
    <div className="space-y-4">
      {!isPanelOpen && <div className="flex justify-end">{panelToggle}</div>}

      <div
        ref={workspaceRef}
        style={{ "--workspace-h": workspaceHeight === null ? undefined : `${workspaceHeight}px` } as React.CSSProperties}
        className="flex flex-col gap-6 lg:h-[var(--workspace-h,calc(100dvh-16rem))] lg:min-h-[32rem] lg:gap-0"
      >
      <div ref={panelsRef} className="flex flex-col gap-6 lg:min-h-0 lg:flex-1 lg:flex-row lg:gap-0">
        <div className="flex h-[480px] min-w-0 flex-1 flex-col lg:h-auto">
          {!!meeting.turns?.length && !showDraft && !useStreamedFinal && <label className="mb-3 flex items-center gap-2 text-sm">
            {locale === "vi" ? "Lượt ghi" : "Recording turn"}
            <select className="max-w-full rounded-lg border border-line bg-white px-2 py-1" value={turnFilter}
              onChange={(event) => setTurnFilter(event.target.value)}>
              <option value="">{locale === "vi" ? "Tất cả lượt" : "All turns"}</option>
              {meeting.turns.map((turn) => <option key={turn.id} value={turn.id}>
                {turn.label || formatDuration(turn.audio_offset_start)}
              </option>)}
            </select>
          </label>}
          {transcript.isError ? (
            <Alert
              action={
                <Button size="sm" onClick={() => void transcript.refetch()} className="shrink-0">
                  <RefreshCw aria-hidden="true" className="h-3.5 w-3.5" />
                  <span>Thử Lại</span>
                </Button>
              }
            >
              Không thể tải phiên âm. {getErrorMessage(transcript.error, "")}
            </Alert>
          ) : showDraft ? (
            <LiveTranscriptPanel lines={draftLines} partial="" available fill />
          ) : (
            <TranscriptFeed
              segments={visibleSegments}
              currentTime={currentTime}
              speakerTones={speakerTones}
              isPlaying={isPlaying}
              citationTarget={citationTarget}
              selectedIds={selectedSet}
              onToggleSelect={handleToggleSelect}
              onSelectAll={handleSelectAll}
              onClearSelection={handleClearSelection}
              onSegmentClick={(segment) => handleSeek(segment.start_time)}
              onUpdateContent={handleUpdateSegment}
              onRenameSpeaker={handleRenameSpeaker}
              onDeleteSegment={handleDeleteSegment}
              readOnly={!canEdit || useStreamedFinal}
            />
          )}
        </div>

        {isPanelOpen && (
          <ResizeHandle
            orientation="vertical"
            label="Đổi chiều rộng cột bên phải"
            value={panelWidth}
            limits={panelLimits}
            onChange={setPanelWidth}
            onReset={resetPanelWidth}
            className="hidden lg:flex"
          />
        )}

        {/* Hidden rather than unmounted: a streaming answer keeps running while collapsed. */}
        <div
          style={{ "--panel-w": `${panelWidth}px` } as React.CSSProperties}
          className={cn(
            "h-[560px] w-full shrink-0 flex-col lg:h-auto lg:w-[var(--panel-w)]",
            isPanelOpen ? "flex" : "hidden"
          )}
        >
            <Card padded={false} className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl">
              <div className="flex shrink-0 items-center gap-2 border-b border-line px-4">
                <TabBar
                  label="Bảng thông tin bản ghi"
                  items={TABS}
                  value={activeTab}
                  onChange={setActiveTab}
                  className="flex-1"
                />
                {canSeeHistory && (
                  <Button
                    size="icon-sm"
                    onClick={() => setHistoryOpen(true)}
                    aria-label="Lịch sử thay đổi"
                    title="Lịch sử thay đổi"
                  >
                    <History aria-hidden="true" className="h-4 w-4" />
                  </Button>
                )}
                {panelToggle}
              </div>

              <div className="min-h-0 flex-1 overflow-hidden">
                {activeTab === "details" && (
                  <MeetingDetailsPanel
                    meeting={meeting}
                    segments={segments}
                    speakerTones={speakerTones}
                    currentUserId={user?.id ?? null}
                    currentUserName={user?.full_name ?? null}
                    canEdit={canEdit && !useStreamedFinal}
                    onRenameSpeaker={handleRenameSpeaker}
                  />
                )}
                {activeTab === "summary" && (
                  <MemoSummaryPanel
                    meetingId={meeting.id}
                    summaryStatus={meeting.summary_status}
                    targetTaskId={taskId}
                    canEdit={canEdit}
                  />
                )}
                {activeTab === "chat" && (
                  <MemoAssistantPane
                    meetingId={meeting.id}
                    canUseAgentTools={meeting.can_use_agent_tools}
                    onCitation={handleCitation}
                    getUiContext={getUiContext}
                    selection={selection}
                    suggestion={suggestion}
                    onAddContext={handleAddContext}
                    onRemoveContext={handleRemoveContext}
                    onClearContext={handleClearSelection}
                  />
                )}
                {activeTab === "docs" && (
                  <MemoArtifactsPanel meetingId={meeting.id} canDelete={canManage} />
                )}
              </div>
            </Card>
        </div>
      </div>

      {tracksOpen && (
        <ResizeHandle
          orientation="horizontal"
          label="Đổi chiều cao thanh phát âm thanh"
          value={playerHeight}
          limits={playerLimits}
          onChange={setPlayerHeight}
          onReset={resetPlayerHeight}
          className="hidden lg:flex"
        />
      )}

      <div
        style={{ "--player-h": `${playerHeight}px` } as React.CSSProperties}
        className={cn("min-h-0 lg:shrink-0", tracksOpen ? "lg:h-[var(--player-h)]" : "lg:mt-4")}
      >
        <SpeakerTimeline
          actions={<MeetingHeader meeting={meeting} />}
          tracksOpen={tracksOpen}
          onTracksOpenChange={setTracksOpen}
          ref={timelineRef}
          audioUrl={audio.data ?? null}
          audioLoading={audio.isLoading || audio.isFetching}
          audioUnavailable={audio.isError}
          onAudioError={() => audio.refetch()}
          durationSec={meeting.duration_seconds}
          segments={segments}
          currentTime={currentTime}
          speakerTones={speakerTones}
          onTimeUpdate={setCurrentTime}
          onPlayingChange={handlePlayingChange}
          onSegmentClick={(segment) => handleSeek(segment.start_time)}
        />
      </div>
      </div>

      {historyOpen && (
        <ChangeHistoryDrawer
          meetingId={meeting.id}
          onClose={() => setHistoryOpen(false)}
          canEdit={canEdit}
        />
      )}
    </div>
  );
}
