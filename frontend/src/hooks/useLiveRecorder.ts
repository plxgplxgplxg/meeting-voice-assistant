"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useCreateMeeting, useUploadRecording } from "@/hooks/useMeetings";
import { getErrorMessage } from "@/lib/api";
import { extensionForRecording, pickRecordingFormat } from "@/lib/recording-format";

interface LiveRecorder {
  isRecording: boolean;
  isPaused: boolean;
  isFinalizing: boolean;
  elapsedSeconds: number;
  errorMessage: string | null;
  start: (title: string) => Promise<void>;
  togglePause: () => void;
  stopAndUpload: () => Promise<void>;
}

/**
 * Microphone recording session of the live page.
 *
 * Creates the meeting when recording starts, tracks elapsed time while not paused, and on
 * stop uploads the recording and reports the meeting id through ``onFinished``.
 *
 * @param onFinished - Called with the meeting id once the recording has been uploaded.
 * @returns Recording state and the start, pause and stop actions.
 */
export function useLiveRecorder(onFinished: (meetingId: string) => void): LiveRecorder {
  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [meetingId, setMeetingId] = useState<string | null>(null);
  const [isFinalizing, setIsFinalizing] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const createMeeting = useCreateMeeting();
  const uploadRecording = useUploadRecording();

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    if (!isRecording || isPaused) return;
    const timer = setInterval(() => setElapsedSeconds((seconds) => seconds + 1), 1000);
    return () => clearInterval(timer);
  }, [isRecording, isPaused]);

  const start = useCallback(
    async (title: string): Promise<void> => {
      setErrorMessage(null);
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = stream;
        const format = pickRecordingFormat((mimeType) => MediaRecorder.isTypeSupported(mimeType));
        const mediaRecorder = new MediaRecorder(stream, format ? { mimeType: format.mimeType } : undefined);
        mediaRecorderRef.current = mediaRecorder;
        chunksRef.current = [];
        mediaRecorder.ondataavailable = (event) => {
          if (event.data.size > 0) chunksRef.current.push(event.data);
        };

        const meeting = await createMeeting.mutateAsync(
          title.trim() || `Ghi Âm Trực Tiếp ${new Date().toLocaleTimeString("vi-VN")}`
        );
        setMeetingId(meeting.id);

        mediaRecorder.start(1000);
        setIsRecording(true);
        setIsPaused(false);
        setElapsedSeconds(0);
      } catch (error: unknown) {
        setErrorMessage(
          getErrorMessage(error, "Không thể bắt đầu ghi âm. Vui lòng cấp quyền microphone.")
        );
      }
    },
    [createMeeting]
  );

  const togglePause = useCallback((): void => {
    const mediaRecorder = mediaRecorderRef.current;
    if (!mediaRecorder || !isRecording) return;
    if (isPaused) {
      mediaRecorder.resume();
    } else {
      mediaRecorder.pause();
    }
    setIsPaused(!isPaused);
  }, [isPaused, isRecording]);

  const stopAndUpload = useCallback(async (): Promise<void> => {
    const mediaRecorder = mediaRecorderRef.current;
    if (!mediaRecorder) return;
    setIsFinalizing(true);

    const stopped = new Promise<void>((resolve) => {
      mediaRecorder.addEventListener("stop", () => resolve(), { once: true });
    });
    mediaRecorder.stop();
    await stopped;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;

    if (!meetingId) {
      setIsFinalizing(false);
      return;
    }
    try {
      const mimeType = mediaRecorder.mimeType || "audio/webm";
      const recording = new Blob(chunksRef.current, { type: mimeType });
      await uploadRecording.mutateAsync({
        meetingId,
        recording,
        fileName: `live_recording_${meetingId}.${extensionForRecording(mimeType)}`,
      });
      onFinished(meetingId);
    } catch (error: unknown) {
      setErrorMessage(getErrorMessage(error, "Không thể tải lên bản ghi âm."));
      setIsFinalizing(false);
    }
  }, [meetingId, onFinished, uploadRecording]);

  return { isRecording, isPaused, isFinalizing, elapsedSeconds, errorMessage, start, togglePause, stopAndUpload };
}
