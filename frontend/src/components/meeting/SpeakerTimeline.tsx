"use client";

import React, {
  forwardRef,
  memo,
  useEffect,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
} from "react";
import { ChevronDown, ChevronUp, Pause, Play, RotateCcw, RotateCw, ZoomIn, ZoomOut } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Alert } from "@/components/ui/Alert";
import { SegmentedControl, type Segment } from "@/components/ui/SegmentedControl";
import { useStableCallback } from "@/hooks/useStableCallback";
import { displaySpeaker } from "@/lib/speaker-label";
import { speakerKey } from "@/lib/speaker-key";
import { FALLBACK_TONE, type SpeakerTone } from "@/lib/speaker-colors";
import { cn, formatDuration } from "@/lib/utils";
import type { TranscriptSegment } from "@/types/api";

export type TimelineSegment = Pick<
  TranscriptSegment,
  "id" | "speaker_label" | "speaker_id" | "start_time" | "end_time" | "content" | "turn_id"
> & { sequence_order?: number };

export interface SpeakerTimelineHandle {
  seekTo: (seconds: number, options?: { play?: boolean }) => void;
  play: () => void;
  pause: () => void;
}

interface SpeakerTimelineProps {
  actions?: React.ReactNode;
  audioUrl?: string | null;
  durationSec: number;
  segments: TimelineSegment[];
  currentTime: number;
  /** Colour of each speaker identity (``speakerKey``), shared with the transcript list. */
  speakerTones: ReadonlyMap<string, SpeakerTone>;
  onTimeUpdate: (seconds: number) => void;
  /** Called whenever audio starts or stops playing. */
  onPlayingChange?: (playing: boolean) => void;
  onSegmentClick?: (segment: TimelineSegment) => void;
  onAudioError?: () => Promise<unknown> | void;
  audioLoading?: boolean;
  audioUnavailable?: boolean;
  /** Whether the speaker tracks are shown; the parent sizes the player from it. */
  tracksOpen: boolean;
  onTracksOpenChange: (open: boolean) => void;
}

const SPEEDS = [0.75, 1, 1.25, 1.5, 2] as const;
type Speed = `${(typeof SPEEDS)[number]}`;
const SPEED_ITEMS: readonly Segment<Speed>[] = SPEEDS.map((speed) => ({
  key: `${speed}` as Speed,
  label: `${speed}x`,
}));

const MIN_SEGMENT_WIDTH_PCT = 0.5;

interface SpeakerTracksProps {
  speakers: string[];
  segmentsBySpeaker: Map<string, TimelineSegment[]>;
  speakerTones: ReadonlyMap<string, SpeakerTone>;
  duration: number;
  onSegmentSelect: (segment: TimelineSegment) => void;
}

/**
 * Colored rows of segments, one row per speaker.
 *
 * Memoised and independent of the playback position: the position updates several times per
 * second, and re-rendering hundreds of segment blocks each time would make playback janky.
 */
const SpeakerTracks = memo(function SpeakerTracks({
  speakers,
  segmentsBySpeaker,
  speakerTones,
  duration,
  onSegmentSelect,
}: SpeakerTracksProps) {
  return (
    <>
      {speakers.map((speaker) => (
        <div key={speaker} className="relative h-9 overflow-hidden rounded-xl bg-surface">
          {(segmentsBySpeaker.get(speaker) ?? []).map((segment) => (
            <div
              key={segment.id}
              onClick={(event) => {
                event.stopPropagation();
                onSegmentSelect(segment);
              }}
              style={{
                left: `${(segment.start_time / duration) * 100}%`,
                width: `${Math.max(
                  ((segment.end_time - segment.start_time) / duration) * 100,
                  MIN_SEGMENT_WIDTH_PCT
                )}%`,
              }}
              title={`${displaySpeaker(segment.speaker_label)} (${formatDuration(segment.start_time)} - ${formatDuration(segment.end_time)}): ${segment.content}`}
              className={cn(
                "absolute bottom-1 top-1 flex cursor-pointer items-center truncate rounded-md px-2 text-xs font-medium transition-[filter] hover:brightness-95",
                (speakerTones.get(speaker) ?? FALLBACK_TONE).solid
              )}
            >
              <span className="truncate">{segment.content}</span>
            </div>
          ))}
        </div>
      ))}
    </>
  );
});

/**
 * Audio player with a multi-speaker timeline.
 *
 * Exposes ``seekTo``, ``play`` and ``pause`` through its ref so the transcript and the chat
 * citations can drive playback. The heavy track rows are memoised; only the progress fill and
 * the playhead move with the current time.
 *
 * @param props - Audio URL, meeting duration, segments, the shared playback position and callbacks.
 * @returns The player card.
 */
export const SpeakerTimeline = forwardRef<SpeakerTimelineHandle, SpeakerTimelineProps>(
  function SpeakerTimeline(
    { audioUrl, durationSec, segments, currentTime, speakerTones, onTimeUpdate, onPlayingChange, onSegmentClick,
      onAudioError, audioLoading = false, audioUnavailable = false, tracksOpen, onTracksOpenChange, actions },
    ref
  ) {
    const audioRef = useRef<HTMLAudioElement | null>(null);
    const retriedAudioRef = useRef(false);
    const resumeAfterErrorRef = useRef(false);
    const [isPlaying, setIsPlaying] = useState(false);
    const [playbackError, setPlaybackError] = useState<string | null>(null);
    const [playbackRate, setPlaybackRate] = useState<number>(1);
    const [zoom, setZoom] = useState<number>(1);
    const showTracks = tracksOpen;

    useEffect(() => {
      onPlayingChange?.(isPlaying);
    }, [isPlaying, onPlayingChange]);

    const { speakers, speakerLabels, segmentsBySpeaker, effectiveDuration } = useMemo(() => {
      const grouped = new Map<string, TimelineSegment[]>();
      const labels = new Map<string, string>();
      let lastEnd = 0;
      for (const segment of segments) {
        const key = speakerKey(segment);
        const list = grouped.get(key);
        if (list) list.push(segment);
        else {
          grouped.set(key, [segment]);
          labels.set(key, segment.speaker_label);
        }
        lastEnd = Math.max(lastEnd, segment.end_time);
      }
      return {
        speakers: Array.from(grouped.keys()),
        speakerLabels: labels,
        segmentsBySpeaker: grouped,
        effectiveDuration: Math.max(durationSec, lastEnd, 1),
      };
    }, [segments, durationSec]);

    const play = (): void => {
      const audio = audioRef.current;
      if (!audio) return;
      setPlaybackError(null);
      void audio.play().catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") return;
        setIsPlaying(false);
        setPlaybackError("Không thể phát âm thanh. Vui lòng thử tải lại.");
      });
    };

    const pause = (): void => {
      audioRef.current?.pause();
      setIsPlaying(false);
    };

    const moveTo = (seconds: number): number => {
      const clamped = Math.max(0, Math.min(seconds, effectiveDuration));
      if (audioRef.current) audioRef.current.currentTime = clamped;
      onTimeUpdate(clamped);
      return clamped;
    };

    useImperativeHandle(ref, () => ({
      seekTo: (seconds, options) => {
        moveTo(seconds);
        if (options?.play) play();
      },
      play,
      pause,
    }));

    const handleTrackClick = (event: React.MouseEvent<HTMLDivElement>): void => {
      const rect = event.currentTarget.getBoundingClientRect();
      moveTo(((event.clientX - rect.left) / rect.width) * effectiveDuration);
    };

    const handleSegmentSelect = useStableCallback((segment: TimelineSegment): void => {
      moveTo(segment.start_time);
      onSegmentClick?.(segment);
    });

    const handleSpeedChange = (key: Speed): void => {
      const speed = Number(key);
      setPlaybackRate(speed);
      if (audioRef.current) audioRef.current.playbackRate = speed;
    };

    const progress = Math.min(currentTime / effectiveDuration, 1);

    return (
      <Card className="flex h-full min-h-0 flex-col gap-3">
        {audioUrl && (
          <audio
            ref={audioRef}
            src={audioUrl}
            preload="metadata"
            onTimeUpdate={(event) => onTimeUpdate(event.currentTarget.currentTime)}
            onPlay={() => setIsPlaying(true)}
            onPlaying={() => { retriedAudioRef.current = false; }}
            onPause={() => setIsPlaying(false)}
            onEnded={() => setIsPlaying(false)}
            onError={() => {
              const source = audioRef.current?.src;
              resumeAfterErrorRef.current = isPlaying;
              setIsPlaying(false);
              if (!retriedAudioRef.current && onAudioError) {
                retriedAudioRef.current = true;
                setPlaybackError("Đang tải lại âm thanh...");
                void Promise.resolve(onAudioError()).then(() => {
                  if (audioRef.current?.src === source) audioRef.current?.load();
                }).catch(() => setPlaybackError("Không thể tải âm thanh. Vui lòng thử lại."));
              } else {
                resumeAfterErrorRef.current = false;
                setPlaybackError("Không thể tải âm thanh. Vui lòng thử lại.");
              }
            }}
            onCanPlay={() => {
              setPlaybackError(null);
              if (resumeAfterErrorRef.current) {
                resumeAfterErrorRef.current = false;
                play();
              }
            }}
          />
        )}

        <div className="flex shrink-0 flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Button
              variant="primary"
              size="icon"
              onClick={isPlaying ? pause : play}
              title={isPlaying ? "Tạm dừng" : "Phát"}
              disabled={!audioUrl || audioLoading}
            >
              {isPlaying ? (
                <Pause aria-hidden="true" className="h-4 w-4 fill-current" />
              ) : (
                <Play aria-hidden="true" className="ml-0.5 h-4 w-4 fill-current" />
              )}
            </Button>
            <Button size="icon" onClick={() => moveTo(currentTime - 5)} title="Lùi 5 giây">
              <RotateCcw aria-hidden="true" className="h-4 w-4" />
            </Button>
            <Button size="icon" onClick={() => moveTo(currentTime + 5)} title="Tiến 5 giây">
              <RotateCw aria-hidden="true" className="h-4 w-4" />
            </Button>
            <div className="ml-2 font-mono text-[13px] tabular-nums text-ink-soft">
              <span>{formatDuration(currentTime)}</span>
              <span className="mx-1 text-ink-faint">/</span>
              <span>{formatDuration(effectiveDuration)}</span>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2">
            {actions}
            <SegmentedControl
              semantics="toggle"
              size="sm"
              items={SPEED_ITEMS}
              value={`${playbackRate}` as Speed}
              onChange={handleSpeedChange}
            />

            <div className="hidden items-center gap-2 text-ink-muted sm:flex">
              <ZoomOut aria-hidden="true" className="h-3.5 w-3.5" />
              <input
                type="range"
                min={1}
                max={4}
                step={0.5}
                value={zoom}
                aria-label="Thu phóng dòng thời gian"
                onChange={(event) => setZoom(parseFloat(event.target.value))}
                className="h-6 w-20 cursor-pointer accent-ink"
              />
              <ZoomIn aria-hidden="true" className="h-3.5 w-3.5" />
            </div>

            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() => onTracksOpenChange(!showTracks)}
              aria-expanded={showTracks}
              aria-label={showTracks ? "Thu gọn dòng thời gian" : "Mở dòng thời gian"}
              title={showTracks ? "Thu gọn dòng thời gian" : "Mở dòng thời gian"}
            >
              {showTracks ? (
                <ChevronDown aria-hidden="true" className="h-4 w-4" />
              ) : (
                <ChevronUp aria-hidden="true" className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>

        {(audioUnavailable || playbackError) && (
          <Alert action={onAudioError && (
            <Button size="sm" onClick={() => {
              retriedAudioRef.current = false;
              resumeAfterErrorRef.current = false;
              setPlaybackError(null);
              void Promise.resolve(onAudioError()).then(() => audioRef.current?.load());
            }}>Thử lại</Button>
          )}>
            {playbackError ?? "Bản ghi này chưa có tệp âm thanh hoặc không thể tải tệp."}
          </Alert>
        )}
        {audioLoading && <p className="text-xs text-ink-muted">Đang tải âm thanh...</p>}

        {/* Legend outside the track: a label inside it would cover the first segments */}
        {showTracks && (
        <div className="flex shrink-0 flex-wrap gap-1.5" role="group" aria-label="Người nói">
          {speakers.map((speaker) => (
            <span
              key={speaker}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium",
                (speakerTones.get(speaker) ?? FALLBACK_TONE).chip
              )}
            >
              <span aria-hidden="true" className={cn("h-2 w-2 rounded-full", (speakerTones.get(speaker) ?? FALLBACK_TONE).dot)} />
              {displaySpeaker(speakerLabels.get(speaker) ?? speaker)}
            </span>
          ))}
        </div>
        )}

        <div tabIndex={0} role="region" aria-label="Dòng thời gian" className="max-h-60 min-h-0 flex-1 overflow-auto pb-1 lg:max-h-none">
          <div className="relative min-w-full select-none" style={{ width: `${zoom * 100}%` }}>
            <div
              data-seek-track
              onClick={handleTrackClick}
              className={cn("relative h-3 cursor-pointer overflow-hidden rounded-full bg-surface", showTracks && "mb-3")}
            >
              <div
                className="h-full origin-left bg-ink/25"
                style={{ transform: `scaleX(${progress})`, willChange: "transform" }}
              />
            </div>

            {showTracks && (
              <div
                onClick={handleTrackClick}
                className="relative cursor-pointer space-y-2"
              >
                <SpeakerTracks
                  speakers={speakers}
                  segmentsBySpeaker={segmentsBySpeaker}
                  speakerTones={speakerTones}
                  duration={effectiveDuration}
                  onSegmentSelect={handleSegmentSelect}
                />

                <div
                  className="pointer-events-none absolute inset-y-0 z-20 w-0.5 bg-ink"
                  style={{ left: `${progress * 100}%` }}
                >
                  <div className="-ml-[3px] h-2 w-2 rounded-full bg-ink" />
                </div>
              </div>
            )}
          </div>
        </div>
      </Card>
    );
  }
);
