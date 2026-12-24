"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardList } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { SegmentedControl } from "@/components/ui/SegmentedControl";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson, type AssignedTask } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { cn, formatIsoDate } from "@/lib/utils";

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
    <PageHeader title={t("nav_tasks")} actions={
      <SegmentedControl semantics="toggle" value={view} onChange={setView}
        items={[{ key: "assigned", label: t("assigned_me") }, { key: "created", label: t("assigned_by_me") }]} />
    } />
    {(tasks.error || update.error) && <Alert>{getErrorMessage(tasks.error || update.error, t("nav_tasks"))}</Alert>}
    {tasks.isSuccess && rows.length === 0 && <EmptyState icon={ClipboardList} title={t("no_tasks")} />}
    {sections.map(({ label, items }) => items.length > 0 && <section key={label} className="space-y-2">
      <h2 className={cn("text-sm font-semibold", label === "overdue" ? "text-danger-ink" : "text-ink")}>{t(label)}</h2>
      <ul className="divide-y divide-line rounded-2xl border border-line bg-white">{items.map((task) =>
        <li key={task.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3.5">
          <div className="flex items-start gap-3">
            <input type="checkbox" className="mt-0.5 h-4 w-4 accent-ink" aria-label={`${t("mark_done")} ${task.description}`} checked={task.status === "completed"}
              onChange={(event) => update.mutate({ id: task.id, body: { status: event.target.checked ? "completed" : "pending" } })} />
            <div>
              <p className={cn("text-sm font-medium", task.status === "completed" && "text-ink-muted line-through")}>{task.description}</p>
              <p className="text-[13px] text-ink-muted">
                {view === "created" && task.assignee_name && `${task.assignee_name}, `}
                <Link className="hover:text-ink hover:underline" href={`/meetings/${task.meeting_id}?task=${task.id}`}>{task.meeting_title}</Link>
              </p>
            </div>
          </div>
          {view === "created" ? <input key={task.due_date} type="date" aria-label={`${t("due")} ${task.description}`}
            defaultValue={task.due_date?.slice(0, 10)} className="rounded-lg border border-line px-2 py-1 text-[13px]"
            onBlur={(event) => {
              const value = event.target.value;
              if (value !== (task.due_date?.slice(0, 10) ?? "")) update.mutate({ id: task.id, body: { due_date: value ? value + "T17:00:00+07:00" : null } });
            }} /> : <span className="text-[13px] tabular-nums text-ink-muted">{task.due_date ? formatIsoDate(task.due_date) : t("no_due")}</span>}
        </li>)}</ul>
    </section>)}
  </div>;
}
