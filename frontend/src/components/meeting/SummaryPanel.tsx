"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n/I18nProvider";
import React from "react";
import { Check, Copy, RefreshCw } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Inset } from "@/components/ui/Card";
import { Spinner } from "@/components/ui/Spinner";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { useRegenerateSummary, useSummary } from "@/hooks/useSummary";
import { EMPTY_SEGMENTS, useTranscript } from "@/hooks/useTranscript";
import { getErrorMessage } from "@/lib/api";
import { cn, formatDuration } from "@/lib/utils";
import type { SummaryStatus } from "@/types/api";
import { ActionItemsPanel } from "./ActionItemsPanel";

const HEADING = "text-sm font-semibold text-ink";

/** One line of the summary with the moment it was said, linking to that moment. */
function TimedLine({ start, href, children }: { start: number | null; href: string; children: React.ReactNode }) {
  return (
    <li className="flex items-baseline justify-between gap-4 text-sm leading-relaxed text-ink-soft">
      <span>{children}</span>
      {start !== null && (
        <Link href={href} scroll={false} className="shrink-0 font-mono text-xs tabular-nums text-brand hover:underline">{formatDuration(start)}</Link>
      )}
    </li>
  );
}

interface SummaryPanelProps {
  meetingId: string;
  summaryStatus: SummaryStatus;
  canEdit: boolean;
  targetTaskId?: string | null;
}

/**
 * Executive summary, key points and action items of a meeting.
 *
 * @param props - Meeting identifier, the state of its summary and whether the viewer can
 *   change action items.
 * @returns The scrollable summary card.
 */
export function SummaryPanel({ meetingId, summaryStatus, canEdit, targetTaskId }: SummaryPanelProps) {
  const { t } = useI18n();
  const { data: summary, isLoading, isError, error } = useSummary(meetingId);
  const regenerate = useRegenerateSummary(meetingId);
  const { copiedKey, failed, copy } = useCopyToClipboard<"summary">();
  const { data: segments = EMPTY_SEGMENTS } = useTranscript(meetingId);
  const startOf = (order: number | null | undefined): number | null =>
    segments.find((segment) => segment.sequence_order === order)?.start_time ?? null;
  const summaryText = summary
    ? [summary.executive_summary, ...summary.key_points.map((point) => `- ${typeof point === "string" ? point : point.text}`)].filter(Boolean).join("\n")
    : "";

  return (
    <div className="h-full space-y-6 overflow-y-auto p-4">
      {(summaryStatus === "stale" || summaryStatus === "failed") && (
        <Alert
          tone={summaryStatus === "failed" ? "danger" : "warning"}
          action={canEdit ? (
            <Button size="sm" loading={regenerate.isPending} onClick={() => regenerate.mutate()} className="shrink-0">
              {!regenerate.isPending && <RefreshCw aria-hidden="true" className="h-3.5 w-3.5" />}
              <span>Tạo lại</span>
            </Button>
          ) : undefined}
        >
          <span className="font-medium">
            {summaryStatus === "failed" ? "Không thể tạo tóm tắt." : "Tóm tắt đã cũ so với phiên âm"}
          </span>
        </Alert>
      )}

      {summaryStatus === "pending" && (
        <Inset className="flex items-center gap-2 text-sm font-medium text-ink-soft">
          <Spinner />
          <span>Đang tạo tóm tắt</span>
        </Inset>
      )}

      {regenerate.isError && (
        <p className="text-sm font-medium text-danger-ink">
          Không thể tạo lại tóm tắt. {getErrorMessage(regenerate.error, "Vui lòng thử lại.")}
        </p>
      )}

      {isLoading && <Spinner className="text-ink-muted" />}

      {isError && (
        <p className="text-sm font-medium text-danger-ink">
          Không thể tải bản tóm tắt. {getErrorMessage(error, "")}
        </p>
      )}

      {!isLoading && !isError && (
        <>
          <section>
            <div className="mb-1.5 flex items-center justify-between gap-2">
              <h3 className={HEADING}>{t("summary")}</h3>
              {summaryText && (
                <Button
                  size="icon-sm"
                  variant="ghost"
                  onClick={() => void copy("summary", summaryText)}
                  aria-label="Chép tóm tắt"
                  title={copiedKey === "summary" ? "Đã chép" : failed ? "Không chép được" : "Chép tóm tắt"}
                >
                  {copiedKey === "summary" ? (
                    <Check aria-hidden="true" className="h-3.5 w-3.5" />
                  ) : (
                    <Copy aria-hidden="true" className="h-3.5 w-3.5" />
                  )}
                </Button>
              )}
            </div>
            <p className="text-sm leading-relaxed text-ink-soft">{summary?.executive_summary || "Chưa có tóm tắt"}</p>
          </section>

          {!!summary?.decisions?.length && <section>
            <h3 className={cn(HEADING, "mb-1.5")}>{t("decisions")}</h3>
            <ul className="space-y-1.5">{summary.decisions.map((decision, index) => (
              <TimedLine key={index} start={startOf(decision.segment_order)} href={`?line=${decision.segment_order}`}>{decision.text}</TimedLine>
            ))}</ul>
          </section>}
        </>
      )}

      <ActionItemsPanel meetingId={meetingId} canEdit={canEdit} targetTaskId={targetTaskId} />

      {!!summary?.key_points.length && <section>
        <h3 className={cn(HEADING, "mb-1.5")}>Điểm chính</h3>
        <ul className="list-disc space-y-1.5 pl-4 text-sm leading-relaxed text-ink-soft marker:text-ink-faint">
          {summary.key_points.map((point, index) => <li key={index}>{typeof point === "string" ? point : point.text}</li>)}
        </ul>
      </section>}

      {!!summary?.chapters?.length && <section>
        <h3 className={cn(HEADING, "mb-1.5")}>{t("chapters")}</h3>
        <ul className="space-y-1.5">{summary.chapters.map((chapter, index) => (
          <TimedLine key={index} start={startOf(chapter.segment_order) ?? chapter.start ?? null}
            href={chapter.segment_order != null ? `?line=${chapter.segment_order}` : `?t=${chapter.start ?? 0}`}>
            {chapter.title}
          </TimedLine>
        ))}</ul>
      </section>}
    </div>
  );
}
