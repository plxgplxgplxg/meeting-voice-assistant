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
import { MeetingStatusBadge } from "@/components/meeting/MeetingStatusBadge";
import { Alert } from "@/components/ui/Alert";
import { StatusDot } from "@/components/ui/Badge";
import { Button, buttonStyles } from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/PageHeader";
import { PageSpinner } from "@/components/ui/Spinner";
import { fetchApi, getErrorMessage } from "@/lib/api";
import type { AssignedTask } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { Meeting } from "@/types/api";

const HEADING = "mb-3 text-base font-semibold text-ink";
const LIST = "divide-y divide-line overflow-hidden rounded-2xl border border-line bg-white";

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
  const { live = [], upcoming = [], recent = [], due_tasks: dueTasks = [] } = overview.data ?? {};
  const day = new Intl.DateTimeFormat(locale === "vi" ? "vi-VN" : "en", { day: "numeric", month: "numeric" });
  return (
    <div className="space-y-8">
      <PageHeader
        title={t("nav_home")}
        actions={<>
          <Link href="/join" className={buttonStyles({ variant: "ghost" })}>{locale === "vi" ? "Nhập mã" : "Enter code"}</Link>
          <Button variant="primary" onClick={() => router.push("/home?new=1")}><Plus aria-hidden="true" className="h-4 w-4" />{t("new_meeting")}</Button>
        </>}
      />
      {overview.isLoading && <PageSpinner className="py-16" />}
      {overview.isError && <Alert>{getErrorMessage(overview.error, t("nav_meetings"))}</Alert>}
      {!showCreate && user && overview.isSuccess && <Onboarding userId={user.id} meetings={all} />}

      {live.map((meeting) => (
        <section key={meeting.id} aria-label={t("live_now")} className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-line bg-white p-5 shadow-card">
          <div className="min-w-0">
            <p className="flex items-center gap-2 text-[13px] font-medium text-danger-ink"><StatusDot tone="danger" live />{t("live_now")}</p>
            <h2 className="mt-1 truncate text-lg font-semibold text-ink">{meeting.title}</h2>
            {meeting.project && <p className="text-sm text-ink-muted">{meeting.project.name}</p>}
          </div>
          <Link href={`/meetings/${meeting.id}/room`} className={buttonStyles({ variant: "primary" })}>{t("join")}</Link>
        </section>
      ))}

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        {upcoming.length > 0 && <section>
          <h2 className={HEADING}>{t("coming_up")}</h2>
          <ul className={LIST}>{upcoming.map((meeting) => (
            <li key={meeting.id} className="flex items-center gap-3 p-4">
              <Link className="min-w-0 flex-1 hover:text-brand" href={`/meetings/${meeting.id}`}>
                <span className="block truncate text-sm font-medium">{meeting.title}</span>
                <time className="text-[13px] text-ink-muted">{date.format(new Date(meeting.scheduled_start ?? meeting.created_at))}</time>
              </Link>
              <Button size="sm" onClick={() => setBrief(meeting)}>{t("prep")}</Button>
            </li>
          ))}</ul>
        </section>}

        {dueTasks.length > 0 && <section>
          <h2 className={HEADING}><Link href="/tasks" className="hover:underline">{t("due_soon")}</Link></h2>
          <ul className={LIST}>{dueTasks.slice(0, 5).map((task) => (
            <li key={task.id}>
              <Link className="flex items-baseline justify-between gap-4 p-4 hover:text-brand" href={`/meetings/${task.meeting_id}?task=${task.id}`}>
                <span className="min-w-0">
                  <span className="block truncate text-sm font-medium">{task.description}</span>
                  <span className="block truncate text-[13px] text-ink-muted">{task.meeting_title}</span>
                </span>
                {task.due_date && <time className="shrink-0 text-[13px] tabular-nums text-ink-muted">{day.format(new Date(task.due_date))}</time>}
              </Link>
            </li>
          ))}</ul>
        </section>}

        {recent.length > 0 && <section className="lg:col-span-2">
          <h2 className={HEADING}><Link href="/meetings" className="hover:underline">{t("recent")}</Link></h2>
          <ul className={LIST}>{recent.slice(0, 6).map((meeting) => (
            <li key={meeting.id}>
              <Link className="flex items-center justify-between gap-4 p-4 hover:text-brand" href={`/meetings/${meeting.id}`}>
                <span className="min-w-0 truncate text-sm font-medium">{meeting.title}</span>
                <span className="flex shrink-0 items-center gap-3 text-[13px] text-ink-muted">
                  {meeting.phase !== "ready" && <MeetingStatusBadge meeting={meeting} />}
                  <time>{day.format(new Date(meeting.scheduled_start ?? meeting.created_at))}</time>
                </span>
              </Link>
            </li>
          ))}</ul>
        </section>}
      </div>
      {brief && <BriefDialog meetingId={brief.id} editable={brief.my_permission !== "view"} onClose={() => setBrief(undefined)} />}
      {showCreate && <CreateMeetingDialog onClose={() => router.replace("/home")} />}
    </div>
  );
}
