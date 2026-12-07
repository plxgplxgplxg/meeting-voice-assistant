"use client";

import React, { useEffect } from "react";
import { ChevronsDown } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useFollowScroll } from "@/hooks/useFollowScroll";
import type { LiveLine } from "@/hooks/useLiveRecorder";
import { cn, formatDuration } from "@/lib/utils";

interface LiveTranscriptPanelProps {
  lines: LiveLine[];
  partial: string;
  available: boolean;
  fill?: boolean;
}

/** How close to the bottom (px) counts as "at the end" when the reader scrolls back down. */
const AT_END_THRESHOLD_PX = 24;

/**
 * Draft transcript shown while a recording is in progress.
 *
 * The text is recognised on the server as people speak and carries no speaker names; the official
 * transcript with speakers replaces it after the recording is finished. New text keeps the list
 * pinned to the bottom until the reader scrolls up to re-read; scrolling back to the end, or the
 * button that appears meanwhile, resumes following.
 *
 * @param props - Finished lines, the sentence being spoken now, whether the draft is available, and
 *   ``fill`` to take the height of the parent instead of a fixed maximum.
 */
export function LiveTranscriptPanel({ lines, partial, available, fill = false }: LiveTranscriptPanelProps): React.JSX.Element {
  const { containerRef, follow, setFollow, userScrollProps, scrollToEnd } = useFollowScroll();

  useEffect(() => {
    if (follow) scrollToEnd();
  }, [lines.length, partial, follow, scrollToEnd]);

  const handleScroll = (): void => {
    const list = containerRef.current;
    if (!list || follow) return;
    if (list.scrollHeight - list.scrollTop - list.clientHeight <= AT_END_THRESHOLD_PX) setFollow(true);
  };

  return (
    <Card padded={false} className={cn("flex min-h-0 flex-col rounded-xl p-0 text-left", fill && "h-full")} data-testid="live-transcript">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <h2 className="text-sm font-semibold text-ink">Bản nháp</h2>
        <span className="text-xs text-ink-muted">Bản nháp — chưa phân biệt người nói</span>
      </div>
      <div className={cn("relative", fill ? "min-h-0 flex-1" : "")}>
        <div
          ref={containerRef}
          data-testid="live-transcript-list"
          onScroll={handleScroll}
          {...userScrollProps}
          className={cn("space-y-1 overflow-y-auto px-2 py-2", fill ? "h-full" : "max-h-72")}
          aria-live="polite"
        >
          {!available && (
            <p className="px-2 text-sm text-ink-muted">
              Chỉ ghi âm, không có bản nháp. Âm thanh vẫn đang được lưu và sẽ được phiên âm đầy đủ sau khi bạn dừng ghi.
            </p>
          )}
          {available && lines.length === 0 && !partial && (
            <p className="px-2 text-sm text-ink-muted">Hãy bắt đầu nói, chữ sẽ hiện ở đây.</p>
          )}
          {lines.map((line) => (
            <p
              key={`${line.start}-${line.end}`}
              className="rounded-md px-2 py-1.5 text-sm leading-relaxed text-ink transition-colors hover:bg-[#f4f8fc]"
            >
              <span className="mr-2 font-mono text-[11px] font-medium tabular-nums text-ink-muted">{formatDuration(line.start)}</span>
              {line.text}
            </p>
          ))}
          {partial && (
            <p className="rounded-md bg-brand-light/50 px-2 py-1.5 text-sm italic leading-relaxed text-ink-soft">{partial}</p>
          )}
        </div>

        {!follow && (
          <div className="pointer-events-none absolute inset-x-0 bottom-3 flex justify-center">
            <Button
              size="sm"
              className="pointer-events-auto shadow-float"
              data-testid="live-follow-end"
              onClick={() => {
                setFollow(true);
                scrollToEnd("smooth");
              }}
            >
              <ChevronsDown aria-hidden="true" className="h-3.5 w-3.5" />
              <span>Xuống cuối</span>
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}
