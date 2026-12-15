"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RoomAssistant } from "./RoomAssistant";
import { Button } from "@/components/ui/Button";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { useLiveRecorder } from "@/hooks/useLiveRecorder";
import { useMeetingEvents } from "@/hooks/useMeetingEvents";
import { getMeeting } from "@/lib/api/meetings";
import { fetchApi, getErrorMessage, isApiError } from "@/lib/api";
import { mutateJson, type RoomMessage, type RoomNote, type RoomSnapshot, type RecordingTurn } from "@/lib/api/meeting-centric";
import { useAuth } from "@/lib/auth-context";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { queryKeys } from "@/lib/query-keys";
import type { LiveSession } from "@/types/api";

const tabs = ["transcript", "chat", "notes", "agenda", "participants", "ai"] as const;
type RoomTab = typeof tabs[number];
const field = "w-full rounded-lg border border-line bg-white px-3 py-2 text-sm";

function NoteEditor({ note, onSave, readOnly, conflict, onReload }: {
  note: RoomNote; onSave: (note: RoomNote) => Promise<boolean>;
  readOnly: boolean; conflict: boolean; onReload: () => void;
}) {
  const { t, locale } = useI18n();
  const [edit, setEdit] = useState<RoomNote>();
  const value = edit ?? note;
  return <form className="space-y-3" onSubmit={(event) => {
    event.preventDefault();
    void onSave(value).then((saved) => { if (saved) setEdit(undefined); });
  }}>
    <textarea className={field} readOnly={readOnly} rows={12} maxLength={100000} aria-label={t("notes")}
      value={value.content} onChange={(event) => setEdit({ ...value, content: event.target.value })} />
    {conflict && <p role="alert" className="text-sm">{locale === "vi"
      ? "Ghi chú đã được cập nhật ở máy khác." : "Someone else updated this note."}</p>}
    <div className="flex gap-2">
      {!readOnly && <Button type="submit" disabled={!edit || conflict}>{t("send")}</Button>}
      {conflict && <Button type="button" variant="secondary" onClick={() => {
        setEdit(undefined);
        onReload();
      }}>{locale === "vi" ? "Lấy bản mới" : "Load latest"}</Button>}
    </div>
  </form>;
}

/** Render a meeting room and apply authorized room and recording actions. */
export function MeetingRoom({ meetingId }: { meetingId: string }) {
  const { t, locale } = useI18n();
  const { user } = useAuth();
  const router = useRouter();
  const queries = useQueryClient();
  const base = `/meetings/${meetingId}`;
  const meetingKey = queryKeys.meeting(meetingId, null);
  const roomKey = ["meeting-room", meetingId];
  const meeting = useQuery({ queryKey: meetingKey, queryFn: () => getMeeting(meetingId) });
  const room = useQuery({ queryKey: roomKey, queryFn: () => fetchApi<RoomSnapshot>(base + "/room"), refetchInterval: 15000 });
  const events = useMeetingEvents(meetingId, room.isSuccess && room.data.phase === "live");
  const [tab, setTab] = useState<RoomTab>("transcript");
  const [focusedLine, setFocusedLine] = useState<number>();
  const [quote, setQuote] = useState<number>();
  const [endOpen, setEndOpen] = useState(false);
  const [consent, setConsent] = useState(false);
  const messages = useQuery({ queryKey: [...roomKey, "messages"], queryFn: () => fetchApi<RoomMessage[]>(base + "/messages"), enabled: tab === "chat" });
  const note = useQuery({ queryKey: [...roomKey, "notes"], queryFn: () => fetchApi<RoomNote>(base + "/notes"), enabled: tab === "notes" });
  const recorder = useLiveRecorder((id) => router.push(`/meetings/${id}`));
  const action = useMutation({
    mutationFn: async ({ suffix, method = "POST", body, flush = false }: { suffix: string; method?: string; body?: object; flush?: boolean }) => {
      if (flush) await recorder.flushTurn();
      return mutateJson(base + suffix, method, body);
    },
    onSuccess: async (_, variables) => {
      await Promise.all([queries.invalidateQueries({ queryKey: roomKey }), queries.invalidateQueries({ queryKey: meetingKey })]);
      if (variables.suffix === "/end") router.push(base);
    },
  });
  const startMic = useMutation({
    mutationFn: async (turnId?: string) => {
      const session = await fetchApi<LiveSession>(base + "/live-session");
      await recorder.resume(session, turnId ?? room.data?.open_turn?.id);
    },
  });
  const snapshot = room.data;
  const me = snapshot?.participants.find((person) => person.user_id === user?.id);
  const turn = snapshot?.open_turn;
  const manage = meeting.data?.my_permission === "manage";
  const canEdit = manage || meeting.data?.my_permission === "edit";
  const canRecord = canEdit && (manage || !!me?.consent_at);
  const myTurn = !!turn && turn.recorder_user_id === user?.id;
  const live = snapshot?.phase === "live";
  const noteConflict = isApiError(action.error) && action.error.code === "NOTE_VERSION_CONFLICT";
  const error = (noteConflict ? null : action.error) || room.error || meeting.error || startMic.error || messages.error || note.error;

  function sendMessage(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const form = event.currentTarget;
    const body = String(new FormData(form).get("body") ?? "").trim();
    if (body) action.mutate({ suffix: "/messages", body: { body, quote_segment_order: quote } },
      { onSuccess: () => { form.reset(); setQuote(undefined); } });
  }

  return <div className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-semibold">{meeting.data?.title ?? t("nav_meetings")}</h1>
      <div className="flex flex-wrap gap-2">
        <Link href={base} className="self-center text-sm underline">{t("summary")}</Link>
        {meeting.data?.join_code && <Link className="self-center text-sm underline" href={`/join/${meeting.data.join_code}`}>{t("invite")} {meeting.data.join_code}</Link>}
        {manage && live && <Button variant="secondary" onClick={() => setEndOpen(true)}>{t("end_meeting")}</Button>}
        {manage && ["scheduled", "draft"].includes(snapshot?.phase ?? "") && <Button onClick={() => action.mutate({ suffix: "/start" })}>{t("start")}</Button>}
      </div>
    </div>
    {(error || recorder.errorMessage) && <p role="alert" className="text-danger-ink">{recorder.errorMessage || getErrorMessage(error, t("nav_meetings"))}</p>}
    {live && <div className="flex flex-wrap items-center gap-3 rounded-xl border border-line bg-white p-3">
      <span className="font-medium">{turn ? turn.label || t("recording_now") : t("nobody")}</span>
      {!manage && me && !me.consent_at && <label className="flex gap-2 text-sm">
        <input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
        {locale === "vi" ? "Tôi đồng ý ghi âm" : "I consent to recording"}
        <Button size="sm" disabled={!consent} onClick={() => action.mutate({ suffix: "/consent" })}>{t("join")}</Button>
      </label>}
      {!turn && canRecord && <form className="flex min-w-0 flex-wrap gap-2" onSubmit={(event) => {
        event.preventDefault();
        const label = String(new FormData(event.currentTarget).get("label") || "");
        action.mutate({ suffix: "/turns", body: { label } }, { onSuccess: (result) => startMic.mutate((result as RecordingTurn).id) });
      }}><input name="label" aria-label={t("part_ph")} placeholder={t("part_ph")} maxLength={120} className="rounded-lg border border-line px-2" /><Button type="submit">{t("record_my_part")}</Button></form>}
      {myTurn && !recorder.isRecording && <Button loading={startMic.isPending} onClick={() => startMic.mutate()}>{t("record_my_part")}</Button>}
      {recorder.connection === "reconnecting" && <span role="status">{locale === "vi" ? "Đang chờ mạng" : "Waiting for network"}</span>}
      {turn && (myTurn || manage) && <Button variant="secondary" onClick={() => action.mutate({ suffix: myTurn ? "/turns:stop" : "/turns:revoke", flush: myTurn })}>{t("stop")}</Button>}
      {turn && !myTurn && canRecord && <Button variant="secondary" onClick={() => {
        const requested = snapshot.pending_requests.some(({ user_id }) => user_id === user?.id);
        action.mutate({ suffix: "/turns:request", method: requested ? "DELETE" : "POST" });
      }}>{t(snapshot.pending_requests.some(({ user_id }) => user_id === user?.id) ? "requested" : "request_turn")}</Button>}
      {turn && (myTurn || manage) && <select className="max-w-full rounded-lg border border-line p-2 text-sm"
        aria-label={t("pass_turn")} value="" onChange={(event) => {
          if (event.target.value) action.mutate({ suffix: "/turns:pass", body: { to_user_id: event.target.value }, flush: myTurn });
        }}>
        <option value="">{t("pass_turn")}</option>
        {snapshot?.participants.filter((p) => p.user_id && p.user_id !== turn.recorder_user_id && p.status === "joined" && p.role !== "viewer").map((p) =>
          <option key={p.id} value={p.user_id ?? ""}>{p.display_name || p.email}</option>)}
      </select>}
    </div>}
    <div className="flex flex-wrap gap-2 border-b border-line pb-2">
      {tabs.map((name) => <Button key={name} size="sm" aria-pressed={tab === name} variant={tab === name ? "secondary" : "ghost"} onClick={() => setTab(name)}>{t(name)}</Button>)}
    </div>
    {tab === "transcript" && <ol className="space-y-2">
      {(events.final.length ? events.final : events.draft).map((line) => <li id={`rl-${line.order}`}
        className={`scroll-mt-20 rounded-lg border border-line p-3 ${
          focusedLine === line.order || snapshot?.highlights.some((mark) => mark.segment_order === line.order)
            ? "bg-warning-soft" : "bg-white"
        }`} key={line.id}>
        <p>{line.text}</p>
        {canEdit && <div className="mt-1 flex gap-2">
          <Button size="sm" variant="ghost" onClick={() => { setQuote(line.order); setTab("chat"); }}>{t("quote")}</Button>
          <Button size="sm" variant="ghost" onClick={() => action.mutate({ suffix: "/highlights", body: { segment_order: line.order } })}>{t("highlight")}</Button>
          <Button size="sm" variant="ghost" onClick={() => action.mutate({ suffix: "/action-items", body: { description: line.text.slice(0, 2000), source_segment_order: line.order } })}>{t("make_task")}</Button>
        </div>}
      </li>)}
      {recorder.partial && <li className="text-ink-muted">{recorder.partial}</li>}
    </ol>}
    {tab === "chat" && <section className="space-y-4">
      <ol className="space-y-2">{messages.data?.map((message) => <li key={message.id} className="rounded-lg border border-line bg-white p-3">
        <p className="text-sm font-medium">{message.kind === "ai"
          ? `AI · ${message.asked_by_name ?? ""}` : message.author_name}</p>
        {message.quote_text && <blockquote className="border-l-2 border-line pl-2 text-sm text-ink-muted">{message.quote_text}</blockquote>}
        <p className="break-words">{message.body}</p>
        {(manage || message.author_id === user?.id) && <Button variant="ghost" size="sm" onClick={() => action.mutate({ suffix: `/messages/${message.id}`, method: "DELETE" })}>{t("discard")}</Button>}
      </li>)}</ol>
      {canEdit && <form className="flex flex-wrap gap-2" onSubmit={sendMessage}>
        {quote !== undefined && <Button variant="ghost" type="button" onClick={() => setQuote(undefined)}>{t("quote")} S{quote} · {t("cancel")}</Button>}
        <input className={`${field} flex-1`} name="body" aria-label={t("msg_ph")} placeholder={t("msg_ph")} required maxLength={2000} />
        <Button type="submit" loading={action.isPending}>{t("send")}</Button>
      </form>}
    </section>}
    {tab === "notes" && note.data && <NoteEditor note={note.data} readOnly={!canEdit} conflict={noteConflict}
      onReload={() => { action.reset(); void note.refetch(); }}
      onSave={(body) => action.mutateAsync({ suffix: "/notes", method: "PUT", body }).then(() => true, () => false)} />}
    {tab === "agenda" && <section className="space-y-3">
      <ol className="list-decimal space-y-2 pl-5">{snapshot?.agenda.map((item) => <li key={item.id}>{item.title}</li>)}</ol>
      {canEdit && <form className="flex gap-2" onSubmit={(event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const title = String(new FormData(form).get("title") || "").trim();
        if (title) action.mutate({ suffix: "/agenda", method: "PUT", body: { items: [...(snapshot?.agenda ?? []), { title, state: "next" }] } }, { onSuccess: () => form.reset() });
      }}><input className={field} name="title" aria-label={t("agenda")} required maxLength={300} /><Button type="submit">{t("add_agenda")}</Button></form>}
    </section>}
    {tab === "participants" && <section className="space-y-3">
      <ul className="divide-y divide-line">{snapshot?.participants.map((person) => <li key={person.id} className="flex flex-wrap items-center gap-2 py-3">
        <span className="font-medium">{person.display_name || person.email}</span>
        <span className="text-sm text-ink-muted">{person.status === "joined" ? t(person.online ? "online" : "offline") : person.status}</span>
        {manage && person.status === "requested" && <>
          <Button size="sm" onClick={() => action.mutate({ suffix: `/participants/${person.id}:admit` })}>{t("join")}</Button>
          <Button size="sm" variant="ghost" onClick={() => action.mutate({ suffix: `/participants/${person.id}:deny` })}>{t("discard")}</Button>
        </>}
      </li>)}</ul>
      {manage && <form className="flex gap-2" onSubmit={(event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const email = String(new FormData(form).get("email") || "");
        action.mutate({ suffix: "/participants", body: { emails: [email], role: "member" } }, { onSuccess: () => form.reset() });
      }}><input className={field} type="email" name="email" required aria-label={t("email")} /><Button type="submit">{t("invite")}</Button></form>}
    </section>}
    {tab === "ai" && <section className="space-y-3">
      {manage && <label className="flex gap-2"><input type="checkbox" checked={!!snapshot?.ai_enabled}
        onChange={(event) => action.mutate({ suffix: "", method: "PATCH", body: { ai_enabled: event.target.checked } })} />{t("ai_on")}</label>}
      {snapshot && !snapshot.ai_enabled && <p role="status" className="text-sm text-ink-muted">
        {locale === "vi" ? "AI đang tắt" : "The room assistant is off"}
      </p>}
      {snapshot?.ai_enabled && <RoomAssistant meetingId={meetingId} canShare={canEdit} jump={(line) => {
        setFocusedLine(line);
        setTab("transcript");
        requestAnimationFrame(() => document.getElementById(`rl-${line}`)?.scrollIntoView({ block: "center" }));
      }} />}
    </section>}
    {endOpen && <Modal title={t("end_title")} onClose={() => setEndOpen(false)}>
      <p>{t("end_body")}</p>
      <ModalActions><Button variant="ghost" onClick={() => setEndOpen(false)}>{t("cancel")}</Button>
        <Button loading={action.isPending} onClick={() => action.mutate({ suffix: "/end", flush: myTurn })}>{t("end_meeting")}</Button></ModalActions>
    </Modal>}
  </div>;
}
