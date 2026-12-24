"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { getErrorMessage } from "@/lib/api";
import { mutateJson } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { Meeting } from "@/types/api";

/** Offer a short setup flow and show progress from the user's actual activity. */
export function Onboarding({ userId, meetings }: { userId: string; meetings: Meeting[] }) {
  const router = useRouter();
  const { locale, t } = useI18n();
  const key = `mv-onboarding:${userId}`;
  const [step, setStep] = useState(() => typeof window !== "undefined" && !localStorage.getItem(key) && !meetings.length ? 1 : 0);
  const [purpose, setPurpose] = useState("team");
  const demo = useMutation({
    mutationFn: () => mutateJson<Meeting>("/meetings/demo", "POST"),
    onSuccess: (meeting) => router.push(`/meetings/${meeting.id}`),
  });
  const real = meetings.filter((meeting) => !meeting.is_demo);
  const done = [
    real.length > 0,
    real.some((meeting) => meeting.participants?.some((person) => person.role !== "host")),
    real.some((meeting) => (meeting.turns?.length ?? 0) > 0),
  ];

  function finish(): void {
    localStorage.setItem(key, purpose);
    setStep(0);
  }

  if (done.every(Boolean)) return null;
  return <section className="space-y-3 rounded-xl border border-line bg-white p-4">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h2 className="font-medium">{locale === "vi" ? "Bắt đầu với VoiceAssistant" : "Get started with VoiceAssistant"}</h2>
      <Button variant="secondary" loading={demo.isPending} onClick={() => demo.mutate()}>{locale === "vi" ? "Mở cuộc họp mẫu" : "Open sample meeting"}</Button>
    </div>
    {demo.error && <p role="alert">{getErrorMessage(demo.error, t("nav_meetings"))}</p>}
    <ol className="flex flex-wrap gap-4 text-sm">{[t("create_meeting"), t("invite"), t("record_my_part")].map((label, index) =>
      <li key={label}><input type="checkbox" checked={done[index]} disabled aria-label={label} className="mr-2" />{label}</li>)}</ol>
    {step === 1 && <Modal title={locale === "vi" ? "Bạn thường họp về việc gì?" : "What do you meet about?"} onClose={finish}>
      <select aria-label={locale === "vi" ? "Mục đích" : "Purpose"} value={purpose}
        className="w-full rounded-lg border border-line p-2" onChange={(event) => setPurpose(event.target.value)}>
        <option value="team">{locale === "vi" ? "Công việc nhóm" : "Teamwork"}</option>
        <option value="customer">{locale === "vi" ? "Khách hàng" : "Customer meetings"}</option>
        <option value="study">{locale === "vi" ? "Học tập" : "Study"}</option>
      </select>
      <ModalActions><Button variant="primary" onClick={() => setStep(2)}>{locale === "vi" ? "Tiếp tục" : "Continue"}</Button></ModalActions>
    </Modal>}
    {step === 2 && <Modal title={t("gcal")} onClose={finish}>
      <ModalActions><Button variant="ghost" onClick={finish}>{t("dismiss")}</Button>
        <Link className="self-center underline" href="/settings/integrations" onClick={finish}>{t("connect")}</Link>
      </ModalActions>
    </Modal>}
  </section>;
}
