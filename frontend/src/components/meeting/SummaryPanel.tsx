"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n/I18nProvider";
import React from "react";
import { Check, Copy, RefreshCw } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card, Inset } from "@/components/ui/Card";
import { Spinner } from "@/components/ui/Spinner";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { useRegenerateSummary, useSummary } from "@/hooks/useSummary";
import { getErrorMessage } from "@/lib/api";
import type { SummaryStatus } from "@/types/api";
import { ActionItemsPanel } from "./ActionItemsPanel";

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
  const summaryText = summary
    ? [summary.executive_summary, ...summary.key_points.map((point) => `- ${typeof point === "string" ? point : point.text}`)].filter(Boolean).join("\n")
    : "";

  return (
    <Card className="h-full space-y-6 overflow-y-auto">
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
            <div className="mb-2 flex items-center justify-between gap-2">
              <h3 className="text-sm font-medium text-ink">Tóm Tắt</h3>
              {summaryText && (
                <Button size="sm" variant="ghost" onClick={() => void copy("summary", summaryText)}>
                  {copiedKey === "summary" ? (
                    <Check aria-hidden="true" className="h-3.5 w-3.5" />
                  ) : (
                    <Copy aria-hidden="true" className="h-3.5 w-3.5" />
                  )}
                  <span>{copiedKey === "summary" ? "Đã chép" : failed ? "Không chép được" : "Chép tóm tắt"}</span>
                </Button>
              )}
            </div>
            <Inset className="text-sm leading-relaxed text-ink-soft">
              {summary?.executive_summary || "Chưa có tóm tắt"}
            </Inset>
          </section>

          <section>
            <h3 className="mb-2 text-sm font-medium text-ink">Điểm Chính</h3>
            {summary && summary.key_points.length > 0 ? (
              <ul className="space-y-2 text-sm text-ink-soft">
                {summary.key_points.map((point, index) => (
                  <li key={index} className="flex items-start gap-2.5">
                    <i aria-hidden="true" className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-ink" />
                    <span>{typeof point === "string" ? point : point.text}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-ink-muted">Chưa có dữ liệu</p>
            )}
          </section>
          {!!summary?.decisions?.length && <section>
            <h3 className="mb-2 text-sm font-medium">{t("decisions")}</h3>
            <ul className="space-y-2">{summary.decisions.map((decision, index) => <li key={index}>
              {decision.text} {decision.segment_order != null &&
                <Link className="text-sm underline" href={`?line=${decision.segment_order}`}>S{decision.segment_order}</Link>}
            </li>)}</ul>
          </section>}
          {!!summary?.chapters?.length && <section>
            <h3 className="mb-2 text-sm font-medium">{t("chapters")}</h3>
            <ul className="space-y-2">{summary.chapters.map((chapter, index) => <li key={index}>
              <Link className="underline" href={chapter.segment_order != null ? `?line=${chapter.segment_order}` : `?t=${chapter.start ?? 0}`}>{chapter.title}</Link>
            </li>)}</ul>
          </section>}
        </>
      )}

      <div className="border-t border-line pt-5">
        <ActionItemsPanel meetingId={meetingId} canEdit={canEdit} targetTaskId={targetTaskId} />
      </div>
    </Card>
  );
}
