"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { mutateJson } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";

interface Preview { meeting_id: string; title: string; host_name: string }

/** Preview a join code, request admission and record the participant's consent. */
export function JoinMeeting({ initialCode = "" }: { initialCode?: string }) {
  const router = useRouter();
  const { locale, t } = useI18n();
  const [code, setCode] = useState(initialCode);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [waiting, setWaiting] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const membership = useQuery({
    queryKey: ["join-membership", preview?.meeting_id],
    queryFn: () => fetchApi<{ status: string }>(`/meetings/${preview?.meeting_id}/membership`),
    enabled: waiting && !!preview,
    refetchInterval: (query) => ["joined", "declined"].includes(query.state.data?.status ?? "") ? false : 2000,
  });

  async function enter(meetingId: string): Promise<void> {
    await mutateJson(`/meetings/${meetingId}/consent`, "POST");
    router.replace(`/meetings/${meetingId}/room`);
  }

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (!preview) {
        setPreview(await fetchApi<Preview>(`/meetings/join-preview?code=${encodeURIComponent(code.trim())}`));
      } else if (waiting && membership.data?.status === "joined") {
        await enter(preview.meeting_id);
      } else {
        const joined = await mutateJson<{ meeting_id: string; status: string }>("/meetings/join", "POST", { code });
        if (joined.status === "requested") setWaiting(true);
        else await enter(joined.meeting_id);
      }
    } catch (cause) {
      setError(getErrorMessage(cause, t("join")));
    } finally {
      setBusy(false);
    }
  }

  const ready = waiting && membership.data?.status === "joined";
  const declined = membership.data?.status === "declined";
  return <form className="mx-auto max-w-md space-y-5 rounded-xl border border-line bg-white p-6" onSubmit={(event) => void submit(event)}>
    <h1 className="text-xl font-semibold">{preview?.title ?? t("join")}</h1>
    {preview ? <div className="space-y-3 text-sm">
      <p>{t("host")} {preview.host_name}</p>
      {declined ? <p role="alert">{locale === "vi" ? "Host đã từ chối yêu cầu." : "The host denied your request."}</p> :
        waiting && !ready ? <p role="status">{locale === "vi" ? "Đang đợi host cho vào phòng." : "Waiting for the host to admit you."}</p> :
          <label className="flex gap-2"><input required type="checkbox" />
            {locale === "vi" ? "Tôi đồng ý để cuộc họp được ghi âm." : "I consent to this meeting being recorded."}
          </label>}
    </div> : <input autoFocus required minLength={4} maxLength={32} value={code} onChange={(event) => setCode(event.target.value)}
      aria-label={locale === "vi" ? "Mã vào phòng" : "Meeting code"} placeholder={locale === "vi" ? "Mã vào phòng" : "Meeting code"}
      className="w-full rounded-lg border border-line px-3 py-2 uppercase" />}
    {(error || membership.error) && <p role="alert" className="text-danger-ink">{error || getErrorMessage(membership.error, t("join"))}</p>}
    <Button type="submit" variant="primary" loading={busy} disabled={waiting && !ready}>{t("join")}</Button>
    {preview && <Button type="button" variant="ghost" onClick={() => { setPreview(null); setWaiting(false); }}>{t("cancel")}</Button>}
  </form>;
}
