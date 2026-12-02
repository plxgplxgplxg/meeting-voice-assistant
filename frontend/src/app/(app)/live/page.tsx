"use client";

import React, { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { Mic, Radio, Square } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { TextField } from "@/components/ui/Field";
import { PageHeader } from "@/components/ui/PageHeader";
import { useLiveRecorder } from "@/hooks/useLiveRecorder";
import { formatDuration } from "@/lib/utils";

export default function LiveMeetingPage() {
  const router = useRouter();
  const [meetingTitle, setMeetingTitle] = useState("");
  const handleFinished = useCallback(
    (meetingId: string): void => router.push(`/meetings/${meetingId}`),
    [router]
  );
  const recorder = useLiveRecorder(handleFinished);
  const { isRecording, isPaused, isFinalizing, elapsedSeconds, errorMessage } = recorder;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Thu Âm Trực Tiếp"
        actions={
          isRecording && (
            <Badge tone={isPaused ? "warning" : "danger"} pulse={!isPaused} className="h-8 px-3 text-[13px]">
              <Radio aria-hidden="true" className="h-3.5 w-3.5" />
              <span>{isPaused ? "Đang Tạm Dừng" : "Đang Ghi Âm"}</span>
            </Badge>
          )
        }
      />

      {errorMessage && <Alert>{errorMessage}</Alert>}

      <Card className="p-8 text-center">
        {!isRecording ? (
          <div className="mx-auto max-w-md space-y-8 text-left">
            <TextField
              label="Tiêu Đề"
              type="text"
              value={meetingTitle}
              onChange={(e) => setMeetingTitle(e.target.value)}
              placeholder="Thảo luận kỹ thuật dự án"
            />
            <div className="flex justify-center pb-4">
              <Button variant="primary" size="lg" onClick={() => void recorder.start(meetingTitle)}>
                <Mic aria-hidden="true" className="h-4 w-4" />
                <span>Bắt Đầu Ghi Âm</span>
              </Button>
            </div>
          </div>
        ) : (
          <div className="space-y-8">
            <div className="flex flex-col items-center justify-center rounded-2xl bg-surface py-10">
              <div className="text-6xl font-light tabular-nums tracking-tight text-ink">
                {formatDuration(elapsedSeconds)}
              </div>
              <span className="mt-2 text-sm text-ink-muted">{isPaused ? "Tạm dừng" : "Đang thu"}</span>
            </div>

            <div className="flex items-center justify-center gap-3">
              <Button size="lg" onClick={recorder.togglePause}>
                {isPaused ? "Tiếp Tục Thu" : "Tạm Dừng"}
              </Button>
              <Button variant="danger" size="lg" loading={isFinalizing} onClick={() => void recorder.stopAndUpload()}>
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
          </div>
        )}
      </Card>
    </div>
  );
}
