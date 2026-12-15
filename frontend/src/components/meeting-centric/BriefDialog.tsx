"use client";

import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";

interface Brief {
  introduction: string;
  previous: { id: string; title: string } | null;
  open_tasks: { id: string; description: string; assignee: string }[];
  key_points: { text: string; segment_order: number }[];
  suggested_agenda: string[];
  deferred: string[];
}

/** Show a cached pre-meeting brief and append its approved agenda suggestions. */
export function BriefDialog({ meetingId, editable, onClose }: { meetingId: string; editable: boolean; onClose: () => void }) {
  const { t } = useI18n();
  const queries = useQueryClient();
  const base = `/meetings/${meetingId}`;
  const brief = useQuery({ queryKey: ["meeting-brief", meetingId], queryFn: () => fetchApi<Brief>(base + "/brief") });
  const add = useMutation({
    mutationFn: (items: string[]) => mutateJson(base + "/brief:apply-agenda", "POST", { items: items.map((title) => ({ title })) }),
    onSuccess: async () => {
      await queries.invalidateQueries({ queryKey: ["meeting-room", meetingId] });
      onClose();
    },
  });
  const report = brief.data;
  return <Modal title={t("brief_title")} onClose={onClose}>
    {(brief.error || add.error) && <p role="alert">{getErrorMessage(brief.error || add.error, t("brief_title"))}</p>}
    {report && <div className="space-y-4">
      {report.introduction && <p>{report.introduction}</p>}
      {report.previous && <section><h3 className="font-medium">{t("brief_last")}</h3>
        <Link className="underline" href={`/meetings/${report.previous.id}`}>{report.previous.title}</Link>
        <ul className="list-disc pl-5">{report.key_points.map((point) =>
          <li key={point.segment_order}><Link className="underline" href={`/meetings/${report.previous!.id}?line=${point.segment_order}`}>{point.text}</Link></li>)}</ul></section>}
      {!!report.open_tasks.length && <section><h3 className="font-medium">{t("brief_open")}</h3>
        <ul className="list-disc pl-5">{report.open_tasks.map((task) => <li key={task.id}>{task.description} · {task.assignee}</li>)}</ul></section>}
      {!!report.deferred.length && <section><h3 className="font-medium">{t("brief_pending")}</h3>
        <ul className="list-disc pl-5">{report.deferred.map((item) => <li key={item}>{item}</li>)}</ul></section>}
      {!!report.suggested_agenda.length && <section><h3 className="font-medium">{t("brief_agenda")}</h3>
        <ul className="list-disc pl-5">{report.suggested_agenda.map((title) => <li key={title}>{title}</li>)}</ul></section>}
      {!report.previous && !report.open_tasks.length && <p className="text-ink-muted">—</p>}
    </div>}
    <ModalActions>
      {editable && !!report?.suggested_agenda.length && <Button loading={add.isPending}
        onClick={() => add.mutate(report.suggested_agenda)}>{t("add_agenda")}</Button>}
    </ModalActions>
  </Modal>;
}
