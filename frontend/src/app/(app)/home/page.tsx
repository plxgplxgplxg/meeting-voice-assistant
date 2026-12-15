"use client";

import Link from "next/link";
import { useState } from "react";
import { BriefDialog } from "@/components/meeting-centric/BriefDialog";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { Onboarding } from "@/components/meeting-centric/Onboarding";
import { useAuth } from "@/lib/auth-context";
import { CreateMeetingDialog } from "@/components/meeting-centric/CreateMeetingDialog";
import { Button } from "@/components/ui/Button";
import { fetchApi, getErrorMessage } from "@/lib/api";
import type { AssignedTask } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { Meeting } from "@/types/api";

/** Show live rooms, upcoming meetings, recent activity and assigned work. */
export default function HomePage() {
  const router = useRouter();
  const [brief, setBrief] = useState<Meeting>();
  const { user } = useAuth();
  const showCreate = useSearchParams().has("new");
  const { t, locale } = useI18n();
  const overview = useQuery({ queryKey: ["meetings", "home", user?.id], queryFn: () => fetchApi<{
    live: Meeting[]; upcoming: Meeting[]; recent: Meeting[]; due_tasks: AssignedTask[];
  }>("/home/overview") });
  const all = overview.data ? [...overview.data.live, ...overview.data.upcoming, ...overview.data.recent] : [];
  const date = new Intl.DateTimeFormat(locale === "vi" ? "vi-VN" : "en", { dateStyle: "medium", timeStyle: "short" });
  const groups = [
    { label: "live_now", rows: overview.data?.live ?? [] },
    { label: "coming_up", rows: overview.data?.upcoming ?? [] },
    { label: "recent", rows: overview.data?.recent.slice(0, 6) ?? [] },
  ] as const;
  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{t("nav_home")}</h1>
        <div className="flex items-center gap-3">
          <Link href="/join" className="text-sm font-medium underline">{t("join")}</Link>
          <Button onClick={() => router.push("/home?new=1")}><Plus aria-hidden="true" className="h-4 w-4" />{t("new_meeting")}</Button>
        </div>
      </div>
      {!showCreate && user && overview.isSuccess && <Onboarding userId={user.id} meetings={all} />}
      {overview.isError && <p role="alert">{getErrorMessage(overview.error, t("nav_meetings"))}</p>}
      {groups.map(({ label, rows }) => (
        <section key={label} className="space-y-3">
          <h2 className="text-lg font-medium">{t(label)}</h2>
          {rows.length > 0 ? <ul className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{rows.map((meeting) => (
            <li key={meeting.id} className="rounded-xl border border-line bg-white hover:border-ink-muted">
              <Link className="block p-4"
                href={`/meetings/${meeting.id}${meeting.phase === "live" ? "/room" : ""}`}>
                <span className="block font-medium">{meeting.title}</span>
                <time className="text-sm text-ink-muted">{date.format(new Date(meeting.scheduled_start ?? meeting.created_at))}</time>
              </Link>
              {meeting.phase === "scheduled" && <div className="px-4 pb-3">
                <Button size="sm" variant="secondary" onClick={() => setBrief(meeting)}>{t("prep")}</Button>
              </div>}
            </li>
          ))}</ul> : <p className="text-sm text-ink-muted">—</p>}
        </section>
      ))}
      <section className="space-y-3">
        <h2 className="text-lg font-medium"><Link href="/tasks">{t("due_soon")}</Link></h2>
        <ul className="space-y-2">{overview.data?.due_tasks.map((task) => <li key={task.id}><Link className="underline" href={`/meetings/${task.meeting_id}?task=${task.id}`}>{task.description}</Link></li>)}</ul>
      </section>
      {brief && <BriefDialog meetingId={brief.id} editable={brief.my_permission !== "view"} onClose={() => setBrief(undefined)} />}
      {showCreate && <CreateMeetingDialog onClose={() => router.replace("/home")} />}
    </div>
  );
}
