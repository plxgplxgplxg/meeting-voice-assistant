"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useStableCallback } from "@/hooks/useStableCallback";
import { fetchApi, getAccessToken, getErrorMessage } from "@/lib/api";
import { buildBackendUrl } from "@/lib/api/client";
import { finalizeLiveSession, startLiveSession } from "@/lib/api/live";
import { FrameStore } from "@/lib/live/frame-store";
import { useAuth } from "@/lib/auth-context";
import { LiveSocket, type SocketState } from "@/lib/live/live-socket";
import { FRAME_SAMPLES, FrameCutter, PcmResampler, TARGET_SAMPLE_RATE, rmsLevel } from "@/lib/live/pcm";
import type { LiveSession } from "@/types/api";

export type RecorderPhase = "idle" | "starting" | "recording" | "paused" | "finishing";

export interface LiveLine {
  start: number;
  end: number;
  text: string;
}

export interface LiveRecorder {
  phase: RecorderPhase;
  isRecording: boolean;
  isPaused: boolean;
  isFinalizing: boolean;
  elapsedSeconds: number;
  errorMessage: string | null;
  connection: SocketState;
  draftAvailable: boolean;
  partial: string;
  lines: LiveLine[];
  level: number;
  silentSeconds: number;
  quotaMessage: string | null;
  lostSeconds: number;
  devices: MediaDeviceInfo[];
  deviceId: string;
  setDeviceId: (id: string) => void;
  start: (title: string) => Promise<void>;
  resume: (session: LiveSession, turnId?: string) => Promise<void>;
  togglePause: () => void;
  stopAndFinish: () => Promise<void>;
  flushTurn: () => Promise<void>;
}

const FRAME_SECONDS = FRAME_SAMPLES / TARGET_SAMPLE_RATE;
const SILENCE_LEVEL = 0.004;
const SILENCE_WARNING_SECONDS = 30;
const FINISH_WAIT_MS = 15000;

function liveSocketUrl(meetingId: string): string {
  const origin = buildBackendUrl("/").replace(/\/$/, "") || window.location.origin;
  return `${origin.replace(/^http/, "ws")}/api/v1/meetings/${meetingId}/live`;
}

async function freshToken(): Promise<string | null> {
  try {
    await fetchApi("/auth/me");
  } catch {
    return getAccessToken();
  }
  return getAccessToken();
}

/**
 * Live recording: streams microphone audio to the server while it recognises a draft transcript.
 *
 * The audio goes to the server continuously as numbered frames, so closing the tab or losing the
 * network never loses the recording: the server keeps what it stored and the session can be
 * continued or finished later. Pausing stops sending audio and the clock.
 *
 * @param onFinished - Called with the meeting id once the recording was handed to processing.
 * @returns State of the recording and the actions to control it.
 */
export function useLiveRecorder(onFinished: (meetingId: string) => void): LiveRecorder {
  const { user } = useAuth();
  const [phase, setPhase] = useState<RecorderPhase>("idle");
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [connection, setConnection] = useState<SocketState>("closed");
  const [draftAvailable, setDraftAvailable] = useState(true);
  const [partial, setPartial] = useState("");
  const [lines, setLines] = useState<LiveLine[]>([]);
  const [level, setLevel] = useState(0);
  const [silentSeconds, setSilentSeconds] = useState(0);
  const [quotaMessage, setQuotaMessage] = useState<string | null>(null);
  const [lostSeconds, setLostSeconds] = useState(0);
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [deviceId, setDeviceId] = useState("");

  const socketRef = useRef<LiveSocket | null>(null);
  const meetingRef = useRef<string | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const contextRef = useRef<AudioContext | null>(null);
  const pausedRef = useRef(false);
  const framesRef = useRef(0);
  const baseSecondsRef = useRef(0);
  const silenceRef = useRef(0);
  const finishedRef = useRef<((audioSeconds: number) => void) | null>(null);
  const notifyFinished = useStableCallback(onFinished);

  const releaseAudio = useCallback((): void => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    void contextRef.current?.close();
    contextRef.current = null;
  }, []);

  useEffect(() => () => {
    socketRef.current?.close();
    releaseAudio();
  }, [releaseAudio]);

  useEffect(() => {
    if (phase !== "recording" && phase !== "paused") return;
    const warn = (event: BeforeUnloadEvent): void => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [phase]);

  useEffect(() => {
    if (phase !== "recording" || !navigator.wakeLock) return;
    let active = true;
    let lock: WakeLockSentinel | undefined;
    const acquire = async (): Promise<void> => {
      if (document.visibilityState !== "visible" || (lock && !lock.released)) return;
      try {
        const candidate = await navigator.wakeLock.request("screen");
        if (active) lock = candidate;
        else await candidate.release();
      } catch {
        // Some devices or power-saving modes do not grant wake locks.
      }
    };
    void acquire();
    document.addEventListener("visibilitychange", acquire);
    return () => {
      active = false;
      document.removeEventListener("visibilitychange", acquire);
      void lock?.release();
    };
  }, [phase]);

  useEffect(() => {
    const updateNetwork = (): void => socketRef.current?.setNetworkAvailable(navigator.onLine);
    window.addEventListener("online", updateNetwork);
    window.addEventListener("offline", updateNetwork);
    return () => {
      window.removeEventListener("online", updateNetwork);
      window.removeEventListener("offline", updateNetwork);
    };
  }, []);

  const refreshDevices = useCallback(async (): Promise<void> => {
    const all = await navigator.mediaDevices.enumerateDevices();
    setDevices(all.filter((device) => device.kind === "audioinput"));
  }, []);

  const handleSamples = useCallback((samples: Float32Array, resampler: PcmResampler, cutter: FrameCutter): void => {
    const current = rmsLevel(samples);
    setLevel(current);
    const chunkSeconds = samples.length / (contextRef.current?.sampleRate ?? TARGET_SAMPLE_RATE);
    if (pausedRef.current) return;
    silenceRef.current = current < SILENCE_LEVEL ? silenceRef.current + chunkSeconds : 0;
    setSilentSeconds(silenceRef.current >= SILENCE_WARNING_SECONDS ? Math.floor(silenceRef.current) : 0);
    for (const frame of cutter.push(resampler.push(samples))) {
      socketRef.current?.sendAudio(frame);
      framesRef.current += 1;
      if (framesRef.current % 10 === 0) {
        setElapsedSeconds(baseSecondsRef.current + framesRef.current * FRAME_SECONDS);
        setLostSeconds(Math.round((socketRef.current?.lostFrames ?? 0) * FRAME_SECONDS));
      }
    }
  }, []);

  const open = useCallback(
    async (session: LiveSession, turnId?: string): Promise<void> => {
      const audio: MediaTrackConstraints = { echoCancellation: true, noiseSuppression: true };
      if (deviceId) audio.deviceId = { exact: deviceId };
      const stream = await navigator.mediaDevices.getUserMedia({ audio });
      streamRef.current = stream;
      void refreshDevices();

      const context = new AudioContext();
      contextRef.current = context;
      await context.audioWorklet.addModule("/live-worklet.js");
      const resampler = new PcmResampler(context.sampleRate);
      const cutter = new FrameCutter();
      const node = new AudioWorkletNode(context, "live-capture");
      node.port.onmessage = (event: MessageEvent<Float32Array>) => handleSamples(event.data, resampler, cutter);
      const mute = context.createGain();
      mute.gain.value = 0;
      context.createMediaStreamSource(stream).connect(node);
      node.connect(mute).connect(context.destination);

      meetingRef.current = session.meeting_id;
      baseSecondsRef.current = session.audio_seconds;
      framesRef.current = 0;
      pausedRef.current = false;
      silenceRef.current = 0;
      setElapsedSeconds(session.audio_seconds);
      setPartial("");
      setLines([]);
      setDraftAvailable(true);
      setQuotaMessage(null);
      setLostSeconds(0);

      const storage = user && typeof indexedDB !== "undefined"
        ? new FrameStore(`${user.id}/${session.session_id}/${turnId ?? "legacy"}`)
        : undefined;
      const socket = new LiveSocket(liveSocketUrl(session.meeting_id), freshToken, {
        onState: setConnection,
        onPartial: setPartial,
        onFinal: (text, start, end) => {
          setPartial("");
          setLines((current) => [...current, { start, end, text }]);
        },
        onDraftUnavailable: () => setDraftAvailable(false),
        onQuota: (event) =>
          setQuotaMessage(
            event.kind === "exhausted"
              ? "Đã hết thời lượng ghi âm của gói. Bản ghi đang được kết thúc."
              : `Chỉ còn khoảng ${Math.max(1, Math.round(event.remainingSeconds / 60))} phút ghi âm trong gói.`
          ),
        onError: (code, message) => {
          if (code === "TURN_PASSED" || code === "NOT_YOUR_TURN") {
            releaseAudio();
            setPhase("idle");
            return;
          }
          setErrorMessage(message || "Kết nối ghi âm gặp lỗi.");
        },
        onFinished: (seconds) => finishedRef.current?.(seconds),
      }, storage);
      await socket.restore(session.last_seq);
      socketRef.current = socket;
      socket.setNetworkAvailable(navigator.onLine);
      await socket.connect();
      setPhase("recording");
    },
    [deviceId, handleSamples, refreshDevices, releaseAudio, user]
  );

  const fail = useCallback(
    (error: unknown): void => {
      socketRef.current?.close();
      socketRef.current = null;
      releaseAudio();
      setPhase("idle");
      setErrorMessage(
        error instanceof DOMException && error.name === "NotAllowedError"
          ? "Không được cấp quyền microphone. Hãy cho phép microphone trong trình duyệt."
          : getErrorMessage(error, "Không thể bắt đầu ghi âm. Vui lòng kiểm tra microphone.")
      );
    },
    [releaseAudio]
  );

  const start = useCallback(
    async (title: string): Promise<void> => {
      setErrorMessage(null);
      setPhase("starting");
      try {
        const name = title.trim() || `Ghi Âm Trực Tiếp ${new Date().toLocaleTimeString("vi-VN")}`;
        await open(await startLiveSession(name));
      } catch (error: unknown) {
        fail(error);
      }
    },
    [fail, open]
  );

  const resume = useCallback(
    async (session: LiveSession, turnId?: string): Promise<void> => {
      setErrorMessage(null);
      setPhase("starting");
      try {
        await open(session, turnId);
      } catch (error: unknown) {
        fail(error);
      }
    },
    [fail, open]
  );

  const togglePause = useCallback((): void => {
    if (phase !== "recording" && phase !== "paused") return;
    pausedRef.current = phase === "recording";
    setPhase(phase === "recording" ? "paused" : "recording");
  }, [phase]);

  const flushTurn = useCallback(async (): Promise<void> => {
    const socket = socketRef.current;
    if (!socket) return;
    setPhase("finishing");
    releaseAudio();
    try {
      await new Promise<void>((resolve, reject) => {
        const timeout = setTimeout(() => reject(new Error("Audio sync timed out")), FINISH_WAIT_MS);
        finishedRef.current = () => { clearTimeout(timeout); resolve(); };
        socket.finish();
      });
      socket.close();
      socketRef.current = null;
      setPhase("idle");
    } catch (error) {
      setPhase("paused");
      throw error;
    } finally {
      finishedRef.current = null;
    }
  }, [releaseAudio]);

  const stopAndFinish = useCallback(async (): Promise<void> => {
    const meetingId = meetingRef.current;
    if (!meetingId) return;
    try {
      await flushTurn();
      const result = await finalizeLiveSession(meetingId);
      if (result.discarded) {
        setErrorMessage("Không có âm thanh nào được ghi nên bản ghi đã được hủy.");
        setPhase("idle");
        return;
      }
      notifyFinished(meetingId);
    } catch (error: unknown) {
      setErrorMessage(getErrorMessage(error, "Không thể kết thúc bản ghi. Hãy thử lại."));
      setPhase("paused");
    }
  }, [flushTurn, notifyFinished]);

  return {
    phase,
    isRecording: phase === "recording" || phase === "paused" || phase === "finishing",
    isPaused: phase === "paused",
    isFinalizing: phase === "finishing",
    elapsedSeconds,
    errorMessage,
    connection,
    draftAvailable,
    partial,
    lines,
    level,
    silentSeconds,
    quotaMessage,
    lostSeconds,
    devices,
    deviceId,
    setDeviceId,
    start,
    resume,
    togglePause,
    stopAndFinish,
    flushTurn,
  };
}
