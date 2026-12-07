"use client";

import React, { memo, useMemo, useRef, useState } from "react";
import { FileText, History, MessageSquare, PanelRightClose, PanelRightOpen, RefreshCw, Sparkles } from "lucide-react";
import { LiveTranscriptPanel } from "@/components/live/LiveTranscriptPanel";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { SegmentedControl, type Segment } from "@/components/ui/SegmentedControl";
import { cn, formatDuration } from "@/lib/utils";
import { useStableCallback } from "@/hooks/useStableCallback";
import { useAssistantPanelLayout } from "@/hooks/useAssistantPanelLayout";
import { useAudioStreamUrl } from "@/hooks/useAudioStreamUrl";
import type { MeetingEventsState } from "@/hooks/useMeetingEvents";
import { EMPTY_SEGMENTS, useTranscript } from "@/hooks/useTranscript";
import { useTranscriptOperations } from "@/hooks/useTranscriptOperations";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { AssistantUiContext, Citation, Meeting } from "@/types/api";
import { ArtifactsPanel } from "./ArtifactsPanel";
import { AssistantPane } from "./AssistantPane";
import { displaySpeaker } from "@/lib/speaker-label";
import { ChangeHistoryDrawer } from "./ChangeHistoryDrawer";
import { PanelResizer } from "./PanelResizer";
import { SpeakerTimeline, SpeakerTimelineHandle, type TimelineSegment } from "./SpeakerTimeline";
import { SummaryPanel } from "./SummaryPanel";
import { TranscriptFeed } from "./TranscriptFeed";

type WorkspaceTab = "summary" | "chat" | "docs";

interface MeetingWorkspaceProps {
  meeting: Meeting;
  streamed?: MeetingEventsState;
}

const NO_STREAMED: MeetingEventsState = { connected: false, draft: [], final: [] };

const TABS: readonly Segment<WorkspaceTab>[] = [
  { key: "summary", label: "Tóm Tắt & Việc Cần Làm", icon: Sparkles },
  { key: "chat", label: "Trợ Lý", icon: MessageSquare },
  { key: "docs", label: "Tài Liệu", icon: FileText },
];

/**
 * The side panels are memoised: the playback position changes several times per second and
 * must not re-render the summary, the chat or the documents.
 */
const MemoSummaryPanel = memo(SummaryPanel);
const MemoAssistantPane = memo(AssistantPane);
const MemoArtifactsPanel = memo(ArtifactsPanel);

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
  const [currentTime, setCurrentTime] = useState(0);
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("summary");
  const [historyOpen, setHistoryOpen] = useState(false);
  const { isOpen: isPanelOpen, width: panelWidth, toggle: togglePanel, setWidth: setPanelWidth } =
    useAssistantPanelLayout();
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
        speaker_label: segment.speaker ?? "",
        start_time: segment.start,
        end_time: segment.end,
        content: segment.text,
      })),
    [streamed.final]
  );
  const useStreamedFinal = loadedSegments.length === 0 && streamedFinal.length > 0;
  const segments: TimelineSegment[] = useStreamedFinal ? streamedFinal : loadedSegments;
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

  const handleCitation = useStableCallback((citation: Citation): void => {
    const target = citation.segment_id
      ? segments.find((segment) => segment.id === citation.segment_id)
      : segments.find((segment) => citation.start_time >= segment.start_time && citation.start_time < segment.end_time);
    if (target) {
      timelineRef.current?.seekTo(citation.start_time);
      setCurrentTime(citation.start_time);
    }
    setCitationTarget((previous) => ({ citation, request: (previous?.request ?? 0) + 1 }));
  });

  const playingSegment =
    currentTime > 0
      ? segments.find((segment) => currentTime >= segment.start_time && currentTime < segment.end_time)
      : undefined;
  const contextLabel = playingSegment
    ? `${(playingSegment.speaker_label && displaySpeaker(playingSegment.speaker_label)) || "Đoạn"} ${formatDuration(playingSegment.start_time)}`
    : null;

  const getUiContext = useStableCallback((): AssistantUiContext => {
    const playing = currentTime > 0
      ? segments.find((segment) => currentTime >= segment.start_time && currentTime < segment.end_time)
      : undefined;
    return {
      playing_segment_id: playing?.id ?? null,
      playing_time: currentTime > 0 ? currentTime : null,
      selected_segment_ids: [],
      active_tab: "chat",
    };
  });

  const handleUpdateSegment = async (
    segmentId: string,
    content: string
  ): Promise<void> => {
    await updateSegment.mutateAsync({ segmentId, content });
  };

  const handleRenameSpeaker = async (
    oldLabel: string,
    newLabel: string
  ): Promise<void> => {
    await renameSpeakerLabel.mutateAsync({ oldLabel, newLabel });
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

      <div className="flex flex-col gap-6 lg:flex-row">
        <div className="flex h-[480px] min-w-0 flex-1 flex-col lg:h-[min(640px,calc(100dvh-22rem))] lg:min-h-[380px]">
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
              segments={segments}
              currentTime={currentTime}
              citationTarget={citationTarget}
              onSegmentClick={(segment) => handleSeek(segment.start_time)}
              onUpdateContent={handleUpdateSegment}
              onRenameSpeaker={handleRenameSpeaker}
              onDeleteSegment={handleDeleteSegment}
              readOnly={!canEdit || useStreamedFinal}
            />
          )}
        </div>

        {isPanelOpen && <PanelResizer width={panelWidth} onWidthChange={setPanelWidth} />}

        {/* Hidden rather than unmounted: a streaming answer keeps running while collapsed. */}
        <div
          style={{ "--panel-w": `${panelWidth}px` } as React.CSSProperties}
          className={cn(
            "h-[560px] w-full shrink-0 flex-col lg:h-[min(640px,calc(100dvh-22rem))] lg:min-h-[380px] lg:w-[var(--panel-w)]",
            isPanelOpen ? "flex" : "hidden"
          )}
        >
            <div className="mb-3 flex items-center gap-2">
              <SegmentedControl
                semantics="tabs"
                items={TABS}
                value={activeTab}
                onChange={setActiveTab}
                fullWidth
                className="min-w-0 flex-1"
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

            <div className="flex-1 overflow-hidden">
              {activeTab === "summary" && (
                <MemoSummaryPanel
                  meetingId={meeting.id}
                  summaryStatus={meeting.summary_status}
                  canEdit={canEdit}
                />
              )}
              {activeTab === "chat" && (
                <MemoAssistantPane
                  meetingId={meeting.id}
                  canUseAgentTools={meeting.can_use_agent_tools}
                  onCitation={handleCitation}
                  getUiContext={getUiContext}
                  contextLabel={contextLabel}
                />
              )}
              {activeTab === "docs" && (
                <MemoArtifactsPanel meetingId={meeting.id} canDelete={canManage} />
              )}
            </div>
        </div>
      </div>

      <div className="sticky bottom-3 z-30">
        <SpeakerTimeline
          ref={timelineRef}
          audioUrl={audio.data ?? null}
          audioLoading={audio.isLoading || audio.isFetching}
          audioUnavailable={audio.isError}
          onAudioError={() => audio.refetch()}
          durationSec={meeting.duration_seconds}
          segments={segments}
          currentTime={currentTime}
          onTimeUpdate={setCurrentTime}
          onSegmentClick={(segment) => handleSeek(segment.start_time)}
        />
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
