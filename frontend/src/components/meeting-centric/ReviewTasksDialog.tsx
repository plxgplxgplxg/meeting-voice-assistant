"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson, type CalendarState, type Participant } from "@/lib/api/meeting-centric";
import { listActionItems } from "@/lib/api/summary";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { queryKeys } from "@/lib/query-keys";
import type { ActionItem } from "@/types/api";

interface Edit { description?: string; assignee_user_id?: string | null; due_date?: string | null }

/** Edit suggested tasks and queue their delivery only after the user's confirmation. */
export function ReviewTasksDialog({ meetingId, participants, onClose, focusIds, initialCalendar = false }: {
  meetingId: string; participants: Participant[]; onClose: () => void; focusIds?: string[]; initialCalendar?: boolean;
}) {
  const { t } = useI18n();
  const client = useQueryClient();
  const [edits, setEdits] = useState<Record<string, Edit>>({});
  const [excluded, setExcluded] = useState<string[]>([]);
  const [gcal, setGcal] = useState(initialCalendar);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [receipt, setReceipt] = useState<{ sent: string[]; skipped: { id: string; reason: string }[] }>();
  const tasks = useQuery({ queryKey: queryKeys.actionItems(meetingId, null), queryFn: () => listActionItems(meetingId) });
  const integrations = useQuery({ queryKey: ["integrations"], queryFn: () => fetchApi<CalendarState>("/integrations") });
  const items = tasks.data?.filter((item) => item.review_state !== "dismissed" && (!focusIds || focusIds.includes(item.id))) ?? [];
  const connected = !!integrations.data?.google_calendar.connected;

  function patch(id: string, value: Edit): void {
    setEdits((previous) => ({ ...previous, [id]: { ...previous[id], ...value } }));
  }

  async function send(): Promise<void> {
    const selected = items.filter(({ id }) => !excluded.includes(id));
    setError("");
    setPending(true);
    try {
      for (const item of selected) {
        if (edits[item.id]) await mutateJson<ActionItem>(`/action-items/${item.id}`, "PATCH", edits[item.id]);
      }
      setReceipt(await mutateJson(`/meetings/${meetingId}/action-items:send`, "POST", {
        item_ids: selected.map(({ id }) => id), channels: { email: true, gcal: connected && gcal },
      }));
      await client.invalidateQueries({ queryKey: queryKeys.actionItems(meetingId, null) });
    } catch (cause) {
      setError(getErrorMessage(cause, t("review_tasks")));
    } finally {
      setPending(false);
    }
  }

  return <Modal title={t("review_title")} onClose={onClose} size="xl">
    <div className="overflow-x-auto">
      <table className="w-full min-w-[560px] table-fixed text-left text-sm">
        <thead><tr className="border-b border-line"><th className="w-10"><span className="sr-only">{t("status")}</span></th>
          <th className="py-2">{t("task")}</th><th className="w-[28%]">{t("assignee")}</th><th className="w-[22%]">{t("due")}</th></tr></thead>
        <tbody>{items.map((item) => {
          const current = { ...item, ...edits[item.id] };
          return <tr key={item.id} className="border-b border-line">
            <td><input type="checkbox" aria-label={item.description} checked={!excluded.includes(item.id)}
              onChange={(event) => setExcluded((prior) => event.target.checked ? prior.filter((id) => id !== item.id) : [...prior, item.id])} /></td>
            <td className="py-2 pr-2"><input aria-label={t("task")} className="w-full rounded-lg border border-line bg-white px-2.5 py-2 text-sm" maxLength={2000}
              value={current.description} onChange={(event) => patch(item.id, { description: event.target.value })} /></td>
            <td className="pr-2"><select aria-label={t("assignee")} className="w-full rounded-lg border border-line bg-white px-2.5 py-2 text-sm" value={current.assignee_user_id ?? ""}
              onChange={(event) => patch(item.id, { assignee_user_id: event.target.value || null })}>
              <option value="">{t("pick")}</option>
              {participants.filter((person) => person.user_id && ["invited", "joined", "left"].includes(person.status)).map((person) =>
                <option value={person.user_id ?? ""} key={person.id}>{person.display_name || person.email}</option>)}
            </select></td>
            <td><input type="date" aria-label={t("due")} className="w-full rounded-lg border border-line bg-white px-2.5 py-2 text-sm" value={current.due_date?.slice(0, 10) ?? ""}
              onChange={(event) => patch(item.id, { due_date: event.target.value ? event.target.value + "T17:00:00+07:00" : null })} /></td>
          </tr>;
        })}</tbody>
      </table>
    </div>
    <div className="my-4 flex flex-wrap items-center gap-4 text-sm text-ink-soft">
      <span>{t("send_via")} {t("email")}</span>
      {connected ? <label className="flex gap-2"><input type="checkbox" checked={gcal} onChange={(event) => setGcal(event.target.checked)} />{t("gcal")}</label>
        : <Link className="underline" href="/settings/integrations">{t("connect")} {t("gcal")}</Link>}
    </div>
    {(tasks.error || error) && <p role="alert" className="text-danger-ink">{error || getErrorMessage(tasks.error, t("review_tasks"))}</p>}
    {receipt && <p role="status" className="text-sm">
      {t("sent_toast", { n: receipt.sent.length })}
      {receipt.skipped.length > 0 && `. ${t("missing_assignee", { n: receipt.skipped.length })}`}
    </p>}
    <ModalActions><Button variant="ghost" onClick={onClose}>{receipt ? "Đóng" : t("cancel")}</Button>
      <Button variant="primary" loading={pending} disabled={!items.length || items.length === excluded.length || !!receipt}
        onClick={() => void send()}>{t("send_n", { n: items.length - excluded.length })}</Button></ModalActions>
  </Modal>;
}
