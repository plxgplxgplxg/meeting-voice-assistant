"use client";

import React, { useId, useState } from "react";
import { useRouter } from "next/navigation";
import { FileAudio } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { useUploadMeeting } from "@/hooks/useMeetings";
import { getErrorMessage } from "@/lib/api";

interface UploadMeetingModalProps {
  projectId: string | null;
  onClose: () => void;
}

const BYTES_PER_MB = 1024 * 1024;

/**
 * Dialog that uploads an audio file as a new meeting and opens it when the upload succeeds.
 *
 * It is mounted only while open, so its form state resets every time it is reopened.
 *
 * @param props - The project to attach the meeting to (or null) and the close handler.
 * @returns The dialog.
 */
export function UploadMeetingModal({ projectId, onClose }: UploadMeetingModalProps) {
  const router = useRouter();
  const fileInputId = useId();
  const uploadMeeting = useUploadMeeting();
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [meetingTitle, setMeetingTitle] = useState("");

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>): void => {
    const file = event.target.files?.[0];
    if (!file) return;
    setAudioFile(file);
    if (!meetingTitle) setMeetingTitle(file.name.replace(/\.[^/.]+$/, ""));
  };

  const handleSubmit = (event: React.FormEvent): void => {
    event.preventDefault();
    if (!audioFile) return;
    uploadMeeting.mutate(
      { title: meetingTitle.trim() || audioFile.name, file: audioFile, projectId },
      { onSuccess: (result) => router.push(`/meetings/${result.meeting_id}`) }
    );
  };

  return (
    <Modal title="Tải Lên Bản Ghi" size="lg" showCloseButton={false} onClose={onClose}>
      {uploadMeeting.isError && (
        <Alert className="mb-4">{getErrorMessage(uploadMeeting.error, "Tải lên tệp âm thanh thất bại.")}</Alert>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField
          label="Tiêu Đề Bản Ghi"
          type="text"
          required
          value={meetingTitle}
          onChange={(e) => setMeetingTitle(e.target.value)}
          placeholder="Họp đánh giá tiến độ tuần 6"
        />

        <div>
          <label htmlFor={fileInputId} className="mb-1.5 block text-[13px] font-medium text-ink-soft">
            Tệp Âm Thanh
          </label>
          <div className="relative cursor-pointer rounded-2xl border border-dashed border-line-strong bg-surface/60 p-6 text-center transition-colors hover:bg-surface">
            <input
              id={fileInputId}
              type="file"
              accept="audio/*,.mp3,.wav,.m4a,.aac,.flac,.ogg,.webm,.mp4"
              required
              onChange={handleFileChange}
              className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
            />
            <FileAudio aria-hidden="true" className="mx-auto mb-2 h-7 w-7 text-ink-muted" />
            {audioFile ? (
              <div className="text-sm font-medium text-ink">
                {audioFile.name} ({Math.round((audioFile.size / BYTES_PER_MB) * 10) / 10} MB)
              </div>
            ) : (
              <div>
                <span className="text-sm font-medium text-ink">Chọn tệp</span>
                <p className="mt-1 text-[13px] text-ink-muted">MP3, WAV, M4A, AAC, FLAC, OGG, WebM, MP4</p>
              </div>
            )}
          </div>
        </div>

        <ModalActions>
          <Button variant="ghost" onClick={onClose}>
            Hủy
          </Button>
          <Button type="submit" variant="primary" loading={uploadMeeting.isPending} disabled={!audioFile}>
            {uploadMeeting.isPending ? "Đang Tải Lên" : "Xử Lý"}
          </Button>
        </ModalActions>
      </form>
    </Modal>
  );
}
