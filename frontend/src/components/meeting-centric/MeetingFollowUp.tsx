"use client";

import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson } from "@/lib/api/meeting-centric";
import { useAuth } from "@/lib/auth-context";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { Meeting } from "@/types/api";

interface Related { id: string; title: string; why: "same_series" | "same_project" | "same_tag" | "similar" }

const HEADING = "mb-3 text-[15px] font-bold text-ink";

/**
 * Tags of a meeting with the suggested ones, and the meetings related to it.
 *
 * @param props - The meeting being viewed.
 * @returns The two sections, each hidden when it has nothing to show.
 */
export function MeetingFollowUp({ meeting }: { meeting: Meeting }) {
  const { t, locale } = useI18n();
  const { user } = useAuth();
  const queries = useQueryClient();
  const related = useQuery({
    queryKey: ["related-meetings", meeting.id, user?.id],
    queryFn: () => fetchApi<Related[]>(`/meetings/${meeting.id}/related`),
    enabled: !!user && meeting.phase === "ready",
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
  const tags = (meeting.tags ?? []).map((tag) => tag.label || tag.name);
  const suggestions = (summary.data?.suggested_tags ?? []).filter((tag) => !tags.includes(tag));
  return <>
    {(tags.length > 0 || suggestions.length > 0) && <section className="border-t border-line pt-5">
      <h2 className={HEADING}>{t("tags")}</h2>
      <div className="flex flex-wrap items-center gap-1.5 text-[13px]">
        {tags.map((tag) => <Link key={tag} href={`/meetings?tag=${encodeURIComponent(tag)}`} className="rounded-full bg-surface px-2.5 py-1 text-ink hover:bg-surface-hover">{tag}</Link>)}
        {suggestions.map((tag) => <span key={tag} className="rounded-full border border-dashed border-line-strong px-2.5 py-1 text-ink-muted">{tag}</span>)}
        {suggestions.length > 0 && <Button size="sm" variant="ghost" loading={applyTags.isPending} onClick={() => applyTags.mutate()}>
          {locale === "vi" ? "Thêm thẻ gợi ý" : "Add suggested tags"}
        </Button>}
      </div>
      {applyTags.error && <p role="alert" className="mt-2 text-[13px] text-danger-ink">{getErrorMessage(applyTags.error, locale === "vi" ? "Không thể thêm thẻ" : "Could not add tags")}</p>}
    </section>}
    {!!related.data?.length && <section className="border-t border-line pt-5">
      <h2 className={HEADING}>{t("related")}</h2>
      <ul className="space-y-1">{related.data.map((item) => <li key={item.id}>
        <Link className="flex items-baseline justify-between gap-3 rounded-lg py-1.5 text-[13px] hover:text-brand" href={`/meetings/${item.id}`}>
          <span className="truncate font-medium">{item.title}</span>
          <span className="shrink-0 text-ink-muted">{t(item.why === "same_series" ? "follow_from" : item.why)}</span>
        </Link>
      </li>)}</ul>
    </section>}
  </>;
}
