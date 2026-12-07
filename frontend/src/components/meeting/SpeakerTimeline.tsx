"use client";

import React, {
  forwardRef,
  memo,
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
import { cn, formatDuration } from "@/lib/utils";
import type { TranscriptSegment } from "@/types/api";

export type TimelineSegment = Pick<
  TranscriptSegment,
  "id" | "speaker_label" | "start_time" | "end_time" | "content"
>;

export interface SpeakerTimelineHandle {
  seekTo: (seconds: number, options?: { play?: boolean }) => void;
  play: () => void;
  pause: () => void;
}

interface SpeakerTimelineProps {
  audioUrl?: string | null;
  durationSec: number;
  segments: TimelineSegment[];
  currentTime: number;
  onTimeUpdate: (seconds: number) => void;
  onSegmentClick?: (segment: TimelineSegment) => void;
  onAudioError?: () => Promise<unknown> | void;
  audioLoading?: boolean;
  audioUnavailable?: boolean;
}

/** One entry per speaker slot: ``block`` colours a segment on the track, ``chip`` the legend. */
const SPEAKER_TONES: readonly { block: string; chip: string }[] = [
  { block: "bg-info-soft text-info-ink ring-1 ring-inset ring-info-line", chip: "bg-info-soft text-info-ink" },
  { block: "bg-success-soft text-success-ink ring-1 ring-inset ring-success-line", chip: "bg-success-soft text-success-ink" },
  { block: "bg-warning-soft text-warning-ink ring-1 ring-inset ring-warning-line", chip: "bg-warning-soft text-warning-ink" },
  { block: "bg-violet-100 text-violet-900 ring-1 ring-inset ring-violet-200", chip: "bg-violet-100 text-violet-900" },
  { block: "bg-danger-soft text-danger-ink ring-1 ring-inset ring-danger-line", chip: "bg-danger-soft text-danger-ink" },
  { block: "bg-surface-hover text-ink ring-1 ring-inset ring-line-strong", chip: "bg-surface-hover text-ink" },
];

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
  duration,
  onSegmentSelect,
}: SpeakerTracksProps) {
  return (
    <>
      {speakers.map((speaker, index) => (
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
                "absolute bottom-1 top-1 flex cursor-pointer items-center truncate rounded-lg px-2 text-xs font-medium transition-[filter] hover:brightness-95",
                SPEAKER_TONES[index % SPEAKER_TONES.length].block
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
    { audioUrl, durationSec, segments, currentTime, onTimeUpdate, onSegmentClick, onAudioError,
      audioLoading = false, audioUnavailable = false },
    ref
  ) {
    const audioRef = useRef<HTMLAudioElement | null>(null);
    const retriedAudioRef = useRef(false);
    const resumeAfterErrorRef = useRef(false);
    const [isPlaying, setIsPlaying] = useState(false);
    const [playbackError, setPlaybackError] = useState<string | null>(null);
    const [playbackRate, setPlaybackRate] = useState<number>(1);
    const [zoom, setZoom] = useState<number>(1);
    const [showTracks, setShowTracks] = useState(true);

    const { speakers, segmentsBySpeaker, effectiveDuration } = useMemo(() => {
      const grouped = new Map<string, TimelineSegment[]>();
      let lastEnd = 0;
      for (const segment of segments) {
        const list = grouped.get(segment.speaker_label);
        if (list) list.push(segment);
        else grouped.set(segment.speaker_label, [segment]);
        lastEnd = Math.max(lastEnd, segment.end_time);
      }
      return {
        speakers: Array.from(grouped.keys()),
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
      <Card className="space-y-3 shadow-float">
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

        <div className="flex flex-wrap items-center justify-between gap-3">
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

          <div className="flex items-center gap-4">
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
              onClick={() => setShowTracks((value) => !value)}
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
        <div className="flex flex-wrap gap-1.5" aria-label="Người nói">
          {speakers.map((speaker, index) => (
            <span
              key={speaker}
              className={cn(
                "rounded-full px-2.5 py-0.5 text-xs font-medium",
                SPEAKER_TONES[index % SPEAKER_TONES.length].chip
              )}
            >
              {displaySpeaker(speaker)}
            </span>
          ))}
        </div>
        )}

        <div className="overflow-x-auto pb-1">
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
                className="relative max-h-44 cursor-pointer space-y-2 overflow-y-auto"
              >
                <SpeakerTracks
                  speakers={speakers}
                  segmentsBySpeaker={segmentsBySpeaker}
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
