"use client";

import Link from "next/link";
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson } from "@/lib/api/meeting-centric";
import { useAuth } from "@/lib/auth-context";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { BriefDialog } from "./BriefDialog";
import { ReviewTasksDialog } from "./ReviewTasksDialog";
import type { Meeting } from "@/types/api";

interface Related { id: string; title: string; why: "same_series" | "same_project" | "same_tag" | "similar" }

/** Display related meetings and actions available to the host. */
export function MeetingFollowUp({ meeting }: { meeting: Meeting }) {
  const { t, locale } = useI18n();
  const { user } = useAuth();
  const [review, setReview] = useState(false);
  const [brief, setBrief] = useState(false);
  const queries = useQueryClient();
  const related = useQuery({
    queryKey: ["related-meetings", meeting.id, user?.id],
    queryFn: () => fetchApi<Related[]>(`/meetings/${meeting.id}/related`),
    enabled: !!user && meeting.phase === "ready",
  });
  const cancel = useMutation({
    mutationFn: () => mutateJson(`/meetings/${meeting.id}/cancel`, "POST"),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["meeting", meeting.id] }),
  });
  const summary = useQuery({
    queryKey: ["suggested-meeting-tags", meeting.id],
    queryFn: () => fetchApi<{ suggested_tags: string[] }>(`/meetings/${meeting.id}/summary`),
    enabled: !!user && meeting.summary_status === "ready" && meeting.my_permission !== "view",
  });
  const applyTags = useMutation({
    mutationFn: () => mutateJson(`/meetings/${meeting.id}/tags:apply-suggested`, "POST"),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["meeting", meeting.id] }),
  });
  const suggestions = summary.data?.suggested_tags ?? [];
  return <section className="space-y-3">
    {meeting.my_permission === "manage" && meeting.phase === "ready" &&
      <Button variant="secondary" onClick={() => setReview(true)}>{t("review_tasks")}</Button>}
    {user && meeting.phase === "scheduled" && <Button variant="secondary" onClick={() => setBrief(true)}>{t("prep")}</Button>}
    {meeting.my_permission === "manage" && meeting.phase === "scheduled" &&
      <Button variant="secondary" loading={cancel.isPending} onClick={() => cancel.mutate()}>{t("cancel")}</Button>}
    {(related.error || cancel.error) && <p role="alert">{getErrorMessage(related.error || cancel.error, t("related"))}</p>}
    {suggestions.length > 0 && <div className="flex flex-wrap items-center gap-2">
      {suggestions.map((tag) => <span key={tag} className="rounded-full bg-surface px-2 py-1 text-sm">#{tag}</span>)}
      <Button size="sm" variant="secondary" loading={applyTags.isPending} disabled={applyTags.isSuccess}
        onClick={() => applyTags.mutate()}>
        {applyTags.isSuccess ? (locale === "vi" ? "Đã thêm" : "Added") : (locale === "vi" ? "Thêm thẻ gợi ý" : "Apply suggested tags")}
      </Button>
      {applyTags.error && <p role="alert">{getErrorMessage(applyTags.error, locale === "vi" ? "Không thể áp dụng thẻ" : "Could not apply tags")}</p>}
    </div>}
    {!!related.data?.length && <div className="space-y-2">
      <h2 className="font-medium">{t("related")}</h2>
      <ul className="flex flex-wrap gap-2">{related.data.map((item) => <li key={item.id}>
        <Link className="block rounded-lg border border-line bg-white px-3 py-2" href={`/meetings/${item.id}`}>
          {item.title}<small className="ml-2 text-ink-muted">{t(item.why === "same_series" ? "follow_from" : item.why)}</small>
        </Link>
      </li>)}</ul>
    </div>}
    {brief && <BriefDialog meetingId={meeting.id} editable={meeting.my_permission !== "view"} onClose={() => setBrief(false)} />}
    {review && <ReviewTasksDialog meetingId={meeting.id} participants={meeting.participants ?? []} onClose={() => setReview(false)} />}
  </section>;
}
