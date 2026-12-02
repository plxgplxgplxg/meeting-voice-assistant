"use client";

import React, { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Mic, Radio, Square, AlertCircle, Loader2 } from "lucide-react";
import { useCreateMeeting, useUploadRecording } from "@/hooks/useMeetings";
import { getErrorMessage } from "@/lib/api";
import { extensionForRecording, pickRecordingFormat } from "@/lib/recording-format";
import { formatDuration } from "@/lib/utils";

export default function LiveMeetingPage() {
  const router = useRouter();
  const [meetingTitle, setMeetingTitle] = useState("");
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
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (isRecording && !isPaused) {
      timerRef.current = setInterval(() => {
        setElapsedSeconds((prev) => prev + 1);
      }, 1000);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isRecording, isPaused]);

  const startRecording = async () => {
    setErrorMessage(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const format = pickRecordingFormat((mimeType) => MediaRecorder.isTypeSupported(mimeType));
      const mediaRecorder = new MediaRecorder(stream, format ? { mimeType: format.mimeType } : undefined);
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunksRef.current.push(e.data);
        }
      };

      // Create meeting in backend
      const title =
        meetingTitle.trim() ||
        `Ghi Âm Trực Tiếp ${new Date().toLocaleTimeString("vi-VN")}`;
      const meeting = await createMeeting.mutateAsync(title);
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
  };

  const pauseRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      if (isPaused) {
        mediaRecorderRef.current.resume();
        setIsPaused(false);
      } else {
        mediaRecorderRef.current.pause();
        setIsPaused(true);
      }
    }
  };

  const stopAndProcess = async () => {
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

      router.push(`/meetings/${meetingId}`);
    } catch (error: unknown) {
      setErrorMessage(getErrorMessage(error, "Không thể tải lên bản ghi âm."));
      setIsFinalizing(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="pb-4 border-b border-slate-200 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Thu Âm Trực Tiếp
          </h1>
        </div>

        {isRecording && (
          <div
            className={`flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-bold ${
              isPaused
                ? "bg-amber-50 border-amber-200 text-amber-800"
                : "bg-rose-50 border-rose-200 text-rose-700 animate-pulse"
            }`}
          >
            <Radio className={`w-3.5 h-3.5 ${isPaused ? "text-amber-600" : "text-rose-600"}`} />
            <span>{isPaused ? "Đang Tạm Dừng" : "Đang Ghi Âm"}</span>
          </div>
        )}
      </div>

      {errorMessage && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm text-center space-y-6">
        {!isRecording ? (
          <div className="max-w-md mx-auto space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5 text-left">
                Tiêu Đề
              </label>
              <input
                type="text"
                value={meetingTitle}
                onChange={(e) => setMeetingTitle(e.target.value)}
                placeholder="Thảo luận kỹ thuật dự án"
                className="w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-xl text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-600/20 focus:border-emerald-600"
              />
            </div>

            <div className="py-8">
              <button
                onClick={startRecording}
                className="inline-flex items-center gap-3 px-8 py-3.5 text-sm font-bold text-white bg-slate-900 hover:bg-slate-800 rounded-2xl shadow-md transition transform active:scale-95"
              >
                <Mic className="w-5 h-5 text-emerald-400" />
                <span>Bắt Đầu Ghi Âm</span>
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Timer Display */}
            <div className="p-8 rounded-2xl bg-slate-50 border border-slate-100 flex flex-col items-center justify-center">
              <div className="text-5xl font-mono font-extrabold text-slate-900 tracking-wider">
                {formatDuration(elapsedSeconds)}
              </div>
              <span className="text-sm font-medium text-slate-600 mt-2">
                {isPaused ? "Tạm dừng" : "Đang thu"}
              </span>
            </div>

            {/* Action Buttons */}
            <div className="flex justify-center items-center gap-4">
              <button
                onClick={pauseRecording}
                className="px-5 py-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold transition shadow-xs"
              >
                {isPaused ? "Tiếp Tục Thu" : "Tạm Dừng"}
              </button>

              <button
                onClick={stopAndProcess}
                disabled={isFinalizing}
                className="flex items-center gap-2 px-6 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold transition shadow-sm disabled:opacity-50"
              >
                {isFinalizing ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Đang Xử Lý</span>
                  </>
                ) : (
                  <>
                    <Square className="w-3.5 h-3.5 fill-current" />
                    <span>Dừng & Xử Lý</span>
                  </>
                )}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
