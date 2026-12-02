"use client";

import React, { memo, useRef, useState } from "react";
import { FileText, History, MessageSquare, PanelRightClose, PanelRightOpen, RefreshCw, Sparkles } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { SegmentedControl, type Segment } from "@/components/ui/SegmentedControl";
import { cn } from "@/lib/utils";
import { useStableCallback } from "@/hooks/useStableCallback";
import { useAudioStreamUrl } from "@/hooks/useAudioStreamUrl";
import { EMPTY_SEGMENTS, useTranscript } from "@/hooks/useTranscript";
import { useTranscriptOperations } from "@/hooks/useTranscriptOperations";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { Meeting } from "@/types/api";
import { ArtifactsPanel } from "./ArtifactsPanel";
import { AssistantPane } from "./AssistantPane";
import { ChangeHistoryDrawer } from "./ChangeHistoryDrawer";
import { SpeakerTimeline, SpeakerTimelineHandle } from "./SpeakerTimeline";
import { SummaryPanel } from "./SummaryPanel";
import { TranscriptFeed } from "./TranscriptFeed";

type WorkspaceTab = "summary" | "chat" | "docs";

interface MeetingWorkspaceProps {
  meeting: Meeting;
}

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
 * @param props - The meeting being worked on.
 * @returns The workspace layout.
 */
export function MeetingWorkspace({ meeting }: MeetingWorkspaceProps) {
  const timelineRef = useRef<SpeakerTimelineHandle | null>(null);
  const [currentTime, setCurrentTime] = useState(0);
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("summary");
  const [historyOpen, setHistoryOpen] = useState(false);
  const [isPanelOpen, setIsPanelOpen] = useState(true);

  const transcript = useTranscript(meeting.id);
  const { updateSegment, renameSpeakerLabel, deleteSegments } =
    useTranscriptOperations(meeting.id);
  const audio = useAudioStreamUrl(meeting.id, meeting.status === "ready");
  const segments = transcript.data ?? EMPTY_SEGMENTS;
  const { user } = useAuth();
  const canEdit = meeting.my_permission !== "view";
  const canManage = meeting.my_permission === "manage";
  const canSeeHistory = user !== null || canEdit;

  const handleSeek = useStableCallback((seconds: number): void => {
    timelineRef.current?.seekTo(seconds, { play: true });
    setCurrentTime(seconds);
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
    if (!confirm("Xóa đoạn này?")) return;
    await deleteSegments.mutateAsync([segmentId]);
  };

  const panelToggle = (
    <Button
      size="icon-sm"
      onClick={() => setIsPanelOpen((open) => !open)}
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
              {getErrorMessage(transcript.error, "Không thể tải phiên âm.")}
            </Alert>
          ) : (
            <TranscriptFeed
              segments={segments}
              currentTime={currentTime}
              onSegmentClick={(segment) => handleSeek(segment.start_time)}
              onUpdateContent={handleUpdateSegment}
              onRenameSpeaker={handleRenameSpeaker}
              onDeleteSegment={handleDeleteSegment}
              readOnly={!canEdit}
            />
          )}
        </div>

        {/* Hidden rather than unmounted: a streaming answer keeps running while collapsed. */}
        <div
          className={cn(
            "h-[560px] w-full shrink-0 flex-col lg:h-[min(640px,calc(100dvh-22rem))] lg:min-h-[380px] lg:w-[480px]",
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
                  onSeek={handleSeek}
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
          onAudioError={() => void audio.refetch()}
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
