"use client";

import React, { useEffect, useMemo } from "react";
import { ChevronsDown, Highlighter, ListPlus, MessageSquareQuote } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { useFollowScroll } from "@/hooks/useFollowScroll";
import type { RecordingTurn } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { StreamSegment } from "@/lib/meeting-events";
import { groupLinesByTurn } from "@/lib/room-turns";
import { cn, formatDuration } from "@/lib/utils";

interface RoomTranscriptProps {
  lines: StreamSegment[];
  turns: RecordingTurn[];
  /** Words still being recognised on this device. */
  partial: string;
  highlighted: ReadonlySet<number>;
  focusedLine?: number;
  canEdit: boolean;
  emptyText: string;
  nameOf: (userId: string | null) => string;
  onQuote: (order: number) => void;
  onHighlight: (order: number) => void;
  onMakeTask: (line: StreamSegment) => void;
}

/**
 * Draft transcript of the room, grouped by recording turn and pinned to the newest line.
 *
 * Quote, highlight and create-task appear when a line is hovered or focused, so the text stays the
 * most prominent thing on screen. Scrolling up stops the list from following new lines.
 *
 * @param props - Lines, turns, line state and the actions on a line.
 * @returns The scrollable transcript.
 */
export function RoomTranscript({
  lines, turns, partial, highlighted, focusedLine, canEdit, emptyText, nameOf, onQuote, onHighlight, onMakeTask,
}: RoomTranscriptProps) {
  const { t } = useI18n();
  const { containerRef, follow, setFollow, userScrollProps, scrollToEnd } = useFollowScroll();
  const groups = useMemo(() => groupLinesByTurn(lines, turns), [lines, turns]);

  useEffect(() => {
    if (follow && focusedLine === undefined) scrollToEnd();
  }, [follow, focusedLine, lines.length, partial, scrollToEnd]);

  return (
    <div className="relative min-h-0 flex-1">
      <div ref={containerRef} {...userScrollProps} className="h-full overflow-y-auto px-3 py-4 sm:px-5" aria-live="polite">
        {lines.length === 0 && !partial && <p className="px-2 py-10 text-center text-sm text-ink-muted">{emptyText}</p>}
        {groups.map(({ turn, lines: turnLines }, index) => (
          <section key={turn?.id ?? `group-${index}`} className="mb-5">
            {turn && (
              <h2 className="mb-1 flex flex-wrap items-baseline gap-x-2 px-2 text-[13px]">
                <span className="font-medium text-ink">{nameOf(turn.recorder_user_id)}</span>
                {turn.label && <span className="text-ink-muted">{turn.label}</span>}
              </h2>
            )}
            <ol>
              {turnLines.map((line) => (
                <li key={line.id} id={`rl-${line.order}`}
                  className={cn(
                    "group flex items-start gap-3 rounded-lg px-2 py-1.5 hover:bg-surface/70",
                    highlighted.has(line.order) && "bg-warning-soft hover:bg-warning-soft",
                    focusedLine === line.order && "bg-brand-light hover:bg-brand-light"
                  )}>
                  <span className="w-10 shrink-0 pt-1 text-xs tabular-nums text-ink-muted">{formatDuration(line.start)}</span>
                  <p className="min-w-0 flex-1 break-words text-[15px] leading-relaxed text-ink">{line.text}</p>
                  {canEdit && (
                    <div className="flex shrink-0 opacity-0 transition-opacity focus-within:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-60">
                      <Button size="icon-sm" variant="ghost" title={t("quote")} aria-label={t("quote")} onClick={() => onQuote(line.order)}>
                        <MessageSquareQuote aria-hidden="true" className="h-4 w-4" />
                      </Button>
                      <Button size="icon-sm" variant="ghost" title={t("highlight")} aria-label={t("highlight")} onClick={() => onHighlight(line.order)}>
                        <Highlighter aria-hidden="true" className="h-4 w-4" />
                      </Button>
                      <Button size="icon-sm" variant="ghost" title={t("make_task")} aria-label={t("make_task")} onClick={() => onMakeTask(line)}>
                        <ListPlus aria-hidden="true" className="h-4 w-4" />
                      </Button>
                    </div>
                  )}
                </li>
              ))}
            </ol>
          </section>
        ))}
        {partial && <p className="px-2 pl-[60px] text-[15px] leading-relaxed text-ink-muted">{partial}</p>}
      </div>
      {!follow && (
        <div className="pointer-events-none absolute inset-x-0 bottom-3 flex justify-center">
          <Button size="sm" className="pointer-events-auto shadow-float" onClick={() => { setFollow(true); scrollToEnd("smooth"); }}>
            <ChevronsDown aria-hidden="true" className="h-3.5 w-3.5" />
            {t("jump_live")}
          </Button>
        </div>
      )}
    </div>
  );
}
