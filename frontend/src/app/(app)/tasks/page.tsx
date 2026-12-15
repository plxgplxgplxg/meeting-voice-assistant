"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson, type AssignedTask } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";

/** List assigned and created tasks, grouped by deadline. */
export default function TasksPage() {
  const { t } = useI18n();
  const [view, setView] = useState<"assigned" | "created">("assigned");
  const queries = useQueryClient();
  const tasks = useQuery({ queryKey: ["my-tasks", view], queryFn: () => fetchApi<AssignedTask[]>(`/me/action-items?view=${view}`) });
  const update = useMutation({
    mutationFn: ({ id, body }: { id: string; body: object }) => mutateJson(`/action-items/${id}`, "PATCH", body),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["my-tasks"] }),
  });
  const [now] = useState(Date.now);
  const week = new Date(now);
  week.setDate(week.getDate() + (7 - (week.getDay() + 6) % 7));
  week.setHours(0, 0, 0, 0);
  const rows = tasks.data ?? [];
  const sections = [
    { label: "overdue", items: rows.filter((task) => task.status === "pending" && task.due_date && +new Date(task.due_date) < now) },
    { label: "this_week", items: rows.filter((task) => task.status === "pending" && task.due_date && +new Date(task.due_date) >= now && +new Date(task.due_date) < +week) },
    { label: "later", items: rows.filter((task) => task.status === "pending" && (!task.due_date || +new Date(task.due_date) >= +week)) },
    { label: "done", items: rows.filter((task) => task.status === "completed") },
  ] as const;

  return <div className="space-y-6">
    <h1 className="text-2xl font-semibold">{t("nav_tasks")}</h1>
    <div className="flex gap-2">
      <Button aria-pressed={view === "assigned"} variant={view === "assigned" ? "primary" : "secondary"} onClick={() => setView("assigned")}>{t("assigned_me")}</Button>
      <Button aria-pressed={view === "created"} variant={view === "created" ? "primary" : "secondary"} onClick={() => setView("created")}>{t("assigned_by_me")}</Button>
    </div>
    {(tasks.error || update.error) && <p role="alert">{getErrorMessage(tasks.error || update.error, t("nav_tasks"))}</p>}
    {tasks.isSuccess && rows.length === 0 && <p>{t("no_tasks")}</p>}
    {sections.map(({ label, items }) => items.length > 0 && <section key={label} className="space-y-2">
      <h2 className="font-medium">{t(label)}</h2>
      <ul className="divide-y divide-line rounded-xl border border-line bg-white">{items.map((task) =>
        <li key={task.id} className="flex flex-wrap items-center justify-between gap-3 p-3">
          <div className="flex items-start gap-3">
            <input type="checkbox" aria-label={`${t("mark_done")} ${task.description}`} checked={task.status === "completed"}
              onChange={(event) => update.mutate({ id: task.id, body: { status: event.target.checked ? "completed" : "pending" } })} />
            <div><p className="font-medium">{task.description}</p><Link className="text-sm text-ink-muted underline" href={`/meetings/${task.meeting_id}?task=${task.id}`}>{task.meeting_title}</Link></div>
          </div>
          {view === "created" ? <input key={task.due_date} type="date" aria-label={`${t("due")} ${task.description}`}
            defaultValue={task.due_date?.slice(0, 10)} className="rounded border border-line p-1"
            onBlur={(event) => {
              const value = event.target.value;
              if (value !== (task.due_date?.slice(0, 10) ?? "")) update.mutate({ id: task.id, body: { due_date: value ? value + "T17:00:00+07:00" : null } });
            }} /> : <span className="text-sm">{task.due_date?.slice(0, 10) ?? t("no_due")}</span>}
        </li>)}</ul>
    </section>)}
  </div>;
}
