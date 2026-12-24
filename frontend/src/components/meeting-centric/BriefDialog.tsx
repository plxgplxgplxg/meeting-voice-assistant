"use client";

import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { Spinner } from "@/components/ui/Spinner";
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

interface MeetingBriefProps {
  meetingId: string;
  editable: boolean;
  /** Called after the suggested agenda has been added to the meeting. */
  onAgendaAdded?: () => void;
}

const HEADING = "mb-2 text-sm font-medium text-ink";
const LIST = "space-y-1.5 text-sm leading-relaxed text-ink-soft";

/**
 * What to know before a meeting: open tasks, what the previous one left and a suggested agenda.
 *
 * @param props - Meeting identifier, whether the agenda can be changed and the completion callback.
 * @returns The brief with its loading, error and empty states.
 */
export function MeetingBrief({ meetingId, editable, onAgendaAdded }: MeetingBriefProps) {
  const { t, locale } = useI18n();
  const queries = useQueryClient();
  const base = `/meetings/${meetingId}`;
  const brief = useQuery({ queryKey: ["meeting-brief", meetingId], queryFn: () => fetchApi<Brief>(base + "/brief") });
  const add = useMutation({
    mutationFn: (items: string[]) => mutateJson(base + "/brief:apply-agenda", "POST", { items: items.map((title) => ({ title })) }),
    onSuccess: async () => {
      await queries.invalidateQueries({ queryKey: ["meeting-room", meetingId] });
      onAgendaAdded?.();
    },
  });
  const report = brief.data;
  const isEmpty = report && !report.previous && !report.open_tasks.length && !report.suggested_agenda.length;
  return (
    <div className="space-y-5">
      {brief.isLoading && <Spinner className="text-ink-muted" />}
      {(brief.error || add.error) && (
        <p role="alert" className="text-sm text-danger-ink">{getErrorMessage(brief.error || add.error, t("brief_title"))}</p>
      )}
      {isEmpty && (
        <p className="text-sm text-ink-muted">{locale === "vi" ? "Chưa có buổi họp trước để đối chiếu." : "No earlier meeting to look back on."}</p>
      )}
      {!!report?.open_tasks.length && <section><h3 className={HEADING}>{t("brief_open")}</h3>
        <ul className={LIST}>{report.open_tasks.map((task) => (
          <li key={task.id} className="flex justify-between gap-4"><span>{task.description}</span><span className="shrink-0 text-ink-muted">{task.assignee}</span></li>
        ))}</ul></section>}
      {report?.previous && <section>
        <h3 className={HEADING}>{t("brief_last")}: <Link className="underline underline-offset-2" href={`/meetings/${report.previous.id}`}>{report.previous.title}</Link></h3>
        <ul className={LIST}>{report.key_points.map((point) => (
          <li key={point.segment_order}><Link className="hover:text-ink hover:underline" href={`/meetings/${report.previous!.id}?line=${point.segment_order}`}>{point.text}</Link></li>
        ))}</ul></section>}
      {!!report?.deferred.length && <section><h3 className={HEADING}>{t("brief_pending")}</h3>
        <ul className={LIST}>{report.deferred.map((item) => <li key={item}>{item}</li>)}</ul></section>}
      {!!report?.suggested_agenda.length && <section>
        <h3 className={HEADING}>{t("brief_agenda")}</h3>
        <ol className={`${LIST} list-decimal pl-5`}>{report.suggested_agenda.map((title) => <li key={title}>{title}</li>)}</ol>
        {editable && (
          <Button size="sm" className="mt-3" loading={add.isPending} disabled={add.isSuccess} onClick={() => add.mutate(report.suggested_agenda)}>
            {add.isSuccess ? (locale === "vi" ? "Đã thêm vào chương trình" : "Added to the agenda") : t("add_agenda")}
          </Button>
        )}
      </section>}
    </div>
  );
}

/** The pre-meeting brief in a dialog, closed once its agenda has been added. */
export function BriefDialog({ meetingId, editable, onClose }: { meetingId: string; editable: boolean; onClose: () => void }) {
  const { t } = useI18n();
  return (
    <Modal title={t("brief_title")} size="lg" onClose={onClose}>
      <MeetingBrief meetingId={meetingId} editable={editable} onAgendaAdded={onClose} />
    </Modal>
  );
}
