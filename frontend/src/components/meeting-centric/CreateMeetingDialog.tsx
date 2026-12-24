"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { SegmentedControl } from "@/components/ui/SegmentedControl";
import { getErrorMessage } from "@/lib/api";
import { createRoom } from "@/lib/api/meeting-centric";
import { listProjects } from "@/lib/api/projects";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { queryKeys } from "@/lib/query-keys";

const field = "w-full rounded-lg border border-line bg-white px-3 py-2.5 text-sm text-ink";

/** Capture meeting details and open or schedule it. */
export function CreateMeetingDialog({ onClose }: { onClose: () => void }) {
  const { t } = useI18n();
  const router = useRouter();
  const queries = useQueryClient();
  const [schedule, setSchedule] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const projects = useQuery({ queryKey: ["project-picker"], queryFn: listProjects });

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const title = String(fields.get("title") ?? "").trim();
    const planned = String(fields.get("when") ?? "");
    if (!title || (schedule && !planned)) return;
    setBusy(true);
    setError("");
    try {
      const meeting = await createRoom({
        title,
        start_now: !schedule,
        scheduled_start: schedule ? new Date(planned).toISOString() : undefined,
        project_id: String(fields.get("project") || "") || undefined,
        participants: String(fields.get("people") || "").split(/[\s,;]+/).filter(Boolean)
          .map((email) => ({ email, role: "member" })),
        tags: String(fields.get("tags") || "").split(",").map((tag) => tag.trim()).filter(Boolean),
        send_invites: fields.has("send"),
      });
      void queries.invalidateQueries({ queryKey: queryKeys.meetings });
      router.push(`/meetings/${meeting.id}${schedule ? "" : "/room"}`);
    } catch (cause) {
      setError(getErrorMessage(cause, t("new_meeting")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal title={t("new_meeting")} onClose={onClose}>
      <form onSubmit={(event) => void submit(event)} className="space-y-4">
        <input autoFocus className={field} name="title" aria-label={t("title_ph")} placeholder={t("title_ph")} maxLength={255} required />
        <SegmentedControl semantics="toggle" value={schedule ? "later" : "now"} onChange={(key) => setSchedule(key === "later")}
          items={[{ key: "now", label: t("now") }, { key: "later", label: t("schedule") }]} />
        {schedule && <label className="block text-sm">{t("time")}<input className={`${field} mt-1`} type="datetime-local" name="when" required /></label>}
        <label className="block text-sm">{t("project")}
          <select className={`${field} mt-1`} name="project">
            <option value="">{t("none")}</option>
            {(projects.data ?? []).filter((project) => project.my_role !== "viewer").map((project) =>
              <option key={project.id} value={project.id}>{project.name}</option>)}
          </select>
        </label>
        <input className={field} name="people" aria-label={t("add_people")} placeholder={t("add_people")} />
        <input className={field} name="tags" aria-label={t("tags")} placeholder={t("tags_ph")} />
        {schedule && <label className="flex gap-2 text-sm"><input name="send" type="checkbox" defaultChecked />{t("invite_gcal")}</label>}
        {error && <p role="alert" className="text-sm text-danger-ink">{error}</p>}
        <ModalActions><Link href="/meetings" className="mr-auto self-center text-sm underline">{t("upload_existing")}</Link>
          <Button type="submit" variant="primary" loading={busy}>{schedule ? t("schedule") : t("start")}</Button></ModalActions>
      </form>
    </Modal>
  );
}
