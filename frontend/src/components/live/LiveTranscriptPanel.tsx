"use client";

import React, { useEffect, useRef } from "react";
import { Card } from "@/components/ui/Card";
import type { LiveLine } from "@/hooks/useLiveRecorder";
import { cn, formatDuration } from "@/lib/utils";

interface LiveTranscriptPanelProps {
  lines: LiveLine[];
  partial: string;
  available: boolean;
  fill?: boolean;
}

/**
 * Draft transcript shown while a recording is in progress.
 *
 * The text is recognised on the server as people speak and carries no speaker names; the official
 * transcript with speakers replaces it after the recording is finished.
 *
 * @param props - Finished lines, the sentence being spoken now, whether the draft is available, and
 *   ``fill`` to take the height of the parent instead of a fixed maximum.
 */
export function LiveTranscriptPanel({ lines, partial, available, fill = false }: LiveTranscriptPanelProps): React.JSX.Element {
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [lines.length, partial]);

  return (
    <Card className={cn("flex min-h-0 flex-col p-0 text-left", fill && "h-full")} data-testid="live-transcript">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <h2 className="text-sm font-semibold text-ink">Bản nháp</h2>
        <span className="text-xs text-ink-muted">Bản nháp — chưa phân biệt người nói</span>
      </div>
      <div className={cn("space-y-2 overflow-y-auto px-4 py-3", fill ? "min-h-0 flex-1" : "max-h-72")} aria-live="polite">
        {!available && (
          <p className="text-sm text-ink-muted">
            Chỉ ghi âm, không có bản nháp. Âm thanh vẫn đang được lưu và sẽ được phiên âm đầy đủ sau khi bạn dừng ghi.
          </p>
        )}
        {available && lines.length === 0 && !partial && (
          <p className="text-sm text-ink-muted">Hãy bắt đầu nói, chữ sẽ hiện ở đây.</p>
        )}
        {lines.map((line) => (
          <p key={`${line.start}-${line.end}`} className="text-sm text-ink">
            <span className="mr-2 tabular-nums text-xs text-ink-muted">{formatDuration(line.start)}</span>
            {line.text}
          </p>
        ))}
        {partial && <p className="text-sm italic text-ink-muted">{partial}</p>}
        <div ref={endRef} />
      </div>
    </Card>
  );
}
