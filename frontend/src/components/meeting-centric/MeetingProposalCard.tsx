"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { getErrorMessage } from "@/lib/api";
import { mutateJson } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { AgentAction } from "@/types/api";

const titles = {
  task_create: ["Tạo việc", "Create tasks"],
  task_send: ["Duyệt danh sách giao việc", "Review task delivery"],
  agenda_set: ["Cập nhật chương trình họp", "Update agenda"],
  tags_set: ["Thêm thẻ", "Apply tags"],
  email_follow_up: ["Gửi email tiếp nối", "Send follow-up email"],
  email_remind: ["Nhắc qua email", "Send email reminders"],
  meeting_create: ["Lên lịch họp tiếp theo", "Schedule a follow-up"],
} as const;

export function isMeetingProposal(kind: AgentAction["kind"]): kind is keyof typeof titles {
  return Object.hasOwn(titles, kind);
}

function values(input: unknown, field?: string): string[] {
  if (!Array.isArray(input)) return [];
  return input.flatMap((value: unknown) => {
    if (!field) return typeof value === "string" ? [value] : [];
    if (typeof value !== "object" || value === null || !(field in value)) return [];
    const text = (value as Record<string, unknown>)[field];
    return typeof text === "string" ? [text] : [];
  });
}

/** Let the caller inspect, apply or discard a meeting proposal. */
export function MeetingProposalCard({ proposal, onReview }: {
  proposal: AgentAction;
  onReview?: (itemIds: string[], channels: { email: boolean; gcal: boolean }) => void;
}) {
  const { locale, t } = useI18n();
  const vi = locale === "vi";
  const queries = useQueryClient();
  const [decided, setDecided] = useState<AgentAction>();
  const action = decided ?? proposal;
  const apply = useMutation({
    mutationFn: (operation: "apply" | "discard") =>
      mutateJson<AgentAction>(`/agent-actions/${proposal.id}:${operation}`, "POST", {}),
    onSuccess: (result) => {
      setDecided(result);
      void queries.invalidateQueries();
      if (result.result?.review_tasks) {
        const channels = result.result.channels as { email?: boolean; gcal?: boolean } | undefined;
        onReview?.(values(result.result.item_ids), { email: !!channels?.email, gcal: !!channels?.gcal });
      }
    },
  });

  if (!isMeetingProposal(action.kind)) return null;
  const preview = action.preview as Record<string, unknown>;
  const lines = [
    ...values(preview.tasks, "description"),
    ...values(preview.agenda, "title"),
    ...values(preview.tags),
    ...values(preview.recipients),
    ...values(preview.suggested_agenda),
  ];
  const scheduled = typeof preview.when_hint === "string" ? new Date(preview.when_hint) : null;

  return <article className="space-y-2 rounded-xl border border-line bg-white p-4">
    <h4 className="font-medium">{titles[action.kind][vi ? 0 : 1]}</h4>
    {lines.length > 0 && <ul className="list-disc space-y-1 pl-5 text-sm">{lines.map((line, index) =>
      <li key={index}>{line}</li>)}</ul>}
    {typeof preview.summary === "string" && <p className="whitespace-pre-wrap text-sm">{preview.summary}</p>}
    {scheduled && <p className="text-sm">{scheduled.toLocaleString(locale)}</p>}
    {action.status === "proposed" ? <>
      <p className="text-sm text-ink-muted">{vi ? "Cần bạn xác nhận" : "Your confirmation is required"}</p>
      <div className="flex gap-2">
        <Button size="sm" disabled={apply.isPending} onClick={() => apply.mutate("apply")}>
          {action.kind === "email_follow_up" || action.kind === "email_remind" ? t("send") : (vi ? "Xác nhận" : "Confirm")}
        </Button>
        <Button size="sm" variant="secondary" disabled={apply.isPending}
          onClick={() => apply.mutate("discard")}>{t("dismiss")}</Button>
      </div>
    </> : <p role="status" className="text-sm">{action.status === "applied"
      ? (vi ? "Đã xác nhận" : "Confirmed") : (vi ? "Đã đóng đề xuất" : "Proposal closed")}</p>}
    {apply.error && <p role="alert" className="text-sm text-danger-ink">{getErrorMessage(apply.error, t("ask"))}</p>}
  </article>;
}
