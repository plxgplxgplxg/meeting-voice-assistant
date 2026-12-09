"use client";

import React, { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Mic, Radio, Square } from "lucide-react";
import { LiveTranscriptPanel } from "@/components/live/LiveTranscriptPanel";
import { MicLevelMeter } from "@/components/live/MicLevelMeter";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { TextField } from "@/components/ui/Field";
import { PageHeader } from "@/components/ui/PageHeader";
import { useLiveRecorder } from "@/hooks/useLiveRecorder";
import { getErrorMessage } from "@/lib/api";
import { finalizeLiveSession, listOpenLiveSessions } from "@/lib/api/live";
import { queryKeys } from "@/lib/query-keys";
import { formatDuration } from "@/lib/utils";
import type { LiveSession } from "@/types/api";

/** Local record of when the user last confirmed that participants agreed to be recorded. */
const CONSENT_KEY = "recording_consent_acknowledged_at";

interface OpenSessionsProps {
  sessions: LiveSession[];
  busy: boolean;
  onResume: (session: LiveSession) => void;
  onFinish: (session: LiveSession) => void;
}

function OpenSessions({ sessions, busy, onResume, onFinish }: OpenSessionsProps): React.JSX.Element {
  return (
    <Card className="space-y-3 text-left" data-testid="open-live-sessions">
      <div>
        <h2 className="text-sm font-semibold text-ink">Phiên ghi âm bị gián đoạn</h2>
        <p className="text-[13px] text-ink-muted">
          Âm thanh đã ghi vẫn được giữ trên máy chủ. Bạn có thể ghi tiếp hoặc kết thúc để hệ thống xử lý.
        </p>
      </div>
      <ul className="space-y-2">
        {sessions.map((session) => (
          <li key={session.session_id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface px-3.5 py-3">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-ink">{session.title}</p>
              <p className="text-xs text-ink-muted">Đã ghi {formatDuration(session.audio_seconds)}</p>
            </div>
            <div className="flex gap-2">
              <Button size="sm" disabled={busy} onClick={() => onResume(session)}>
                Tiếp tục ghi
              </Button>
              <Button size="sm" variant="danger" disabled={busy} onClick={() => onFinish(session)}>
                Kết thúc & xử lý
              </Button>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export default function LiveMeetingPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [meetingTitle, setMeetingTitle] = useState("");
  const [finishError, setFinishError] = useState<string | null>(null);
  const [finishing, setFinishing] = useState(false);
  const handleFinished = useCallback(
    (meetingId: string): void => router.push(`/meetings/${meetingId}`),
    [router]
  );
  const recorder = useLiveRecorder(handleFinished);
  const { isRecording, isPaused, isFinalizing, elapsedSeconds, errorMessage, connection } = recorder;

  const openSessions = useQuery({
    queryKey: queryKeys.liveSessions,
    queryFn: listOpenLiveSessions,
    enabled: !isRecording,
  });

  const finishOpenSession = async (session: LiveSession): Promise<void> => {
    setFinishError(null);
    setFinishing(true);
    try {
      const result = await finalizeLiveSession(session.meeting_id);
      await queryClient.invalidateQueries({ queryKey: queryKeys.liveSessions });
      if (result.discarded) {
        setFinishError("Bản ghi này chưa có âm thanh nên đã được hủy.");
        return;
      }
      handleFinished(session.meeting_id);
    } catch (error: unknown) {
      setFinishError(getErrorMessage(error, "Không thể kết thúc bản ghi. Hãy thử lại."));
    } finally {
      setFinishing(false);
    }
  };

  const sessions = openSessions.data ?? [];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        title="Thu âm trực tiếp"
        actions={
          isRecording && (
            <Badge tone={isPaused ? "warning" : "danger"} pulse={!isPaused} className="h-8 px-3 text-[13px]">
              <Radio aria-hidden="true" className="h-3.5 w-3.5" />
              <span>{isFinalizing ? "Đang Kết Thúc" : isPaused ? "Đang Tạm Dừng" : "Đang Ghi Âm"}</span>
            </Badge>
          )
        }
      />

      {(errorMessage || finishError) && <Alert>{errorMessage ?? finishError}</Alert>}
      {recorder.quotaMessage && <Alert tone="warning">{recorder.quotaMessage}</Alert>}
      {isRecording && connection === "reconnecting" && (
        <Alert tone="warning">
          Mất kết nối — đang thử lại. Âm thanh vẫn được giữ trên máy và sẽ được gửi lại khi có mạng.
        </Alert>
      )}
      {recorder.lostSeconds > 0 && (
        <Alert tone="warning">
          Mất kết nối quá lâu nên khoảng {recorder.lostSeconds} giây âm thanh không gửi được và sẽ thiếu trong bản ghi.
        </Alert>
      )}
      {isRecording && !isPaused && recorder.silentSeconds > 0 && (
        <Alert tone="info">
          Không nghe thấy âm thanh trong {recorder.silentSeconds} giây. Hãy kiểm tra microphone hoặc chọn thiết bị khác.
        </Alert>
      )}

      {!isRecording && sessions.length > 0 && (
        <OpenSessions
          sessions={sessions}
          busy={finishing || recorder.phase === "starting"}
          onResume={(session) => void recorder.resume(session)}
          onFinish={(session) => void finishOpenSession(session)}
        />
      )}

      <Card padded={false} className="overflow-hidden border border-line bg-white text-left">
        {!isRecording ? (
          <div className="space-y-6 p-6 sm:p-8">
            <div className="border-b border-line pb-5"><h2 className="text-lg font-semibold text-ink">Phiên ghi âm mới</h2><p className="mt-1 text-sm text-ink-muted">Thiết lập bản ghi và bắt đầu khi mọi người đã sẵn sàng.</p></div>
            <TextField
              label="Tiêu Đề"
              type="text"
              value={meetingTitle}
              onChange={(e) => setMeetingTitle(e.target.value)}
              placeholder="Thảo luận kỹ thuật dự án"
            />
            {recorder.devices.length > 1 && (
              <label className="block space-y-1.5 text-sm font-medium text-ink">
                <span>Microphone</span>
                <select
                  value={recorder.deviceId}
                  onChange={(e) => recorder.setDeviceId(e.target.value)}
                  className="h-10 w-full rounded-xl bg-white px-3 text-sm shadow-hairline"
                >
                  <option value="">Mặc định</option>
                  {recorder.devices.map((device) => (
                    <option key={device.deviceId} value={device.deviceId}>
                      {device.label || "Microphone"}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <p className="text-[13px] leading-relaxed text-ink-muted">
              Hãy xin phép mọi người tham gia trước khi ghi âm. Bấm Bắt Đầu Ghi Âm nghĩa là bạn xác nhận
              những người tham gia đã đồng ý.
            </p>
            <div className="flex justify-end border-t border-line pt-5">
              <Button
                variant="primary"
                size="lg"
                loading={recorder.phase === "starting"}
                onClick={() => {
                  localStorage.setItem(CONSENT_KEY, new Date().toISOString());
                  void recorder.start(meetingTitle);
                }}
              >
                <Mic aria-hidden="true" className="h-4 w-4" />
                <span>Bắt Đầu Ghi Âm</span>
              </Button>
            </div>
          </div>
        ) : (
          <div className="space-y-5 p-6 sm:p-8">
            <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-line bg-surface py-8">
              <div className="text-5xl font-medium tabular-nums tracking-tight text-ink" data-testid="live-elapsed">
                {formatDuration(elapsedSeconds)}
              </div>
              <MicLevelMeter level={recorder.level} active={!isPaused && !isFinalizing} />
              <span className="text-sm text-ink-muted">{isPaused ? "Tạm dừng" : "Đang thu"}</span>
            </div>

            <div className="flex items-center justify-center gap-3">
              <Button size="lg" disabled={isFinalizing} onClick={recorder.togglePause}>
                {isPaused ? "Tiếp Tục Thu" : "Tạm Dừng"}
              </Button>
              <Button variant="danger" size="lg" loading={isFinalizing} onClick={() => void recorder.stopAndFinish()}>
                {isFinalizing ? (
                  "Đang Xử Lý"
                ) : (
                  <>
                    <Square aria-hidden="true" className="h-3.5 w-3.5 fill-current" />
                    <span>Dừng & Xử Lý</span>
                  </>
                )}
              </Button>
            </div>

            <LiveTranscriptPanel lines={recorder.lines} partial={recorder.partial} available={recorder.draftAvailable} />
          </div>
        )}
      </Card>
    </div>
  );
}
