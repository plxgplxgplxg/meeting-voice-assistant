"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Link2 } from "lucide-react";
import { RoomAssistant } from "./RoomAssistant";
import { AgendaPanel, ChatPanel, NotesPanel, PeoplePanel } from "./RoomPanels";
import { RoomRecordingBar } from "./RoomRecordingBar";
import { RoomTranscript } from "./RoomTranscript";
import { Alert } from "@/components/ui/Alert";
import { Button, buttonStyles } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { TabBar } from "@/components/ui/TabBar";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { useLiveRecorder } from "@/hooks/useLiveRecorder";
import { useMeetingEvents } from "@/hooks/useMeetingEvents";
import { getMeeting } from "@/lib/api/meetings";
import { fetchApi, getErrorMessage, isApiError } from "@/lib/api";
import { mutateJson, type RoomMessage, type RoomNote, type RoomSnapshot, type RecordingTurn } from "@/lib/api/meeting-centric";
import { useAuth } from "@/lib/auth-context";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { queryKeys } from "@/lib/query-keys";
import { cn } from "@/lib/utils";
import type { LiveSession } from "@/types/api";

type RoomTab = "transcript" | "ai" | "chat" | "notes" | "agenda" | "participants";

/**
 * Live meeting room: the transcript stays on screen, the assistant, chat, notes, agenda and people
 * share the side panel. Below the ``lg`` breakpoint the transcript becomes the first tab.
 *
 * @param props - Identifier of the meeting.
 * @returns The room.
 */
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
  const [notice, setNotice] = useState("");
  // On wide screens the transcript is always visible, so its tab falls back to the assistant.
  const sideTab = tab === "transcript" ? "ai" : tab;
  const messages = useQuery({ queryKey: [...roomKey, "messages"], queryFn: () => fetchApi<RoomMessage[]>(base + "/messages"), enabled: sideTab === "chat" });
  const note = useQuery({ queryKey: [...roomKey, "notes"], queryFn: () => fetchApi<RoomNote>(base + "/notes"), enabled: sideTab === "notes" });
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
  const canRecord = canEdit && !!me?.consent_at;
  const myTurn = !!turn && turn.recorder_user_id === user?.id;
  const live = snapshot?.phase === "live";
  const noteConflict = isApiError(action.error) && action.error.code === "NOTE_VERSION_CONFLICT";
  const error = (noteConflict ? null : action.error) || room.error || meeting.error || startMic.error || messages.error || note.error;

  const lines = events.final.length ? events.final : events.draft;
  const highlighted = useMemo(() => new Set(snapshot?.highlights.map((mark) => mark.segment_order)), [snapshot?.highlights]);
  const { copiedKey, copy } = useCopyToClipboard<"invite">();
  const vi = locale === "vi";
  const waiting = snapshot?.participants.filter((person) => person.status === "requested").length ?? 0;
  const joinCode = meeting.data?.join_code;
  const canStart = manage && ["scheduled", "draft"].includes(snapshot?.phase ?? "");
  const quotedLine = quote === undefined ? null : lines.find((line) => line.order === quote)?.text ?? "";

  const nameOf = (userId: string | null): string => {
    const person = snapshot?.participants.find((candidate) => candidate.user_id === userId);
    return person?.display_name || person?.email || (vi ? "Thành viên" : "Member");
  };
  const jump = (order: number): void => {
    setFocusedLine(order);
    if (!window.matchMedia("(min-width: 1024px)").matches) setTab("transcript");
    requestAnimationFrame(() => document.getElementById(`rl-${order}`)?.scrollIntoView({ block: "center" }));
  };

  const tabs = [
    { key: "transcript" as const, label: t("transcript") },
    { key: "ai" as const, label: t("ai") },
    { key: "chat" as const, label: t("chat") },
    { key: "notes" as const, label: t("notes") },
    { key: "agenda" as const, label: t("agenda") },
    { key: "participants" as const, label: waiting ? `${t("participants")} (${waiting})` : t("participants") },
  ];

  return <div className="flex h-[calc(100dvh-9.5rem)] min-h-[30rem] flex-col gap-4 sm:h-[calc(100dvh-6.5rem)]">
    <div className="flex shrink-0 flex-wrap items-center justify-between gap-3">
      <h1 className="min-w-0 text-xl font-semibold sm:text-2xl">{meeting.data?.title ?? t("nav_meetings")}</h1>
      <div className="flex flex-wrap items-center gap-2">
        {joinCode && <Button onClick={() => void copy("invite", `${window.location.origin}/join/${joinCode}`)} title={joinCode}>
          {copiedKey === "invite" ? <Check aria-hidden="true" className="h-4 w-4 text-success" /> : <Link2 aria-hidden="true" className="h-4 w-4" />}
          {copiedKey === "invite" ? (vi ? "Đã chép link" : "Link copied") : (vi ? "Chép link mời" : "Copy invite link")}
        </Button>}
        {manage && live && <Button variant="danger-outline" onClick={() => setEndOpen(true)}>{t("end_meeting")}</Button>}
        {canStart && <Button variant="primary" onClick={() => action.mutate({ suffix: "/start" })}>{t("start")}</Button>}
        {snapshot && !live && !canStart && <Link href={base} className={buttonStyles({ variant: "primary" })}>{vi ? "Xem kết quả" : "View result"}</Link>}
      </div>
    </div>
    {(error || recorder.errorMessage) && <Alert>{recorder.errorMessage || getErrorMessage(error, t("nav_meetings"))}</Alert>}
    {recorder.quotaMessage && <Alert tone="warning">{recorder.quotaMessage}</Alert>}

    <Card padded={false} className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl">
      {live && snapshot && <RoomRecordingBar
        turn={turn ?? null}
        recorders={snapshot.participants.filter((person) => person.status === "joined" && person.role !== "viewer")}
        requesterIds={snapshot.pending_requests.map((request) => request.user_id)}
        userId={user?.id ?? null} canManage={manage} canRecord={canRecord}
        needsConsent={canEdit && !!me && !me.consent_at}
        recorder={recorder} micPending={startMic.isPending} nameOf={nameOf}
        onConsent={() => action.mutate({ suffix: "/consent" })}
        onStart={(label) => action.mutate({ suffix: "/turns", body: { label } }, { onSuccess: (result) => startMic.mutate((result as RecordingTurn).id) })}
        onResumeMic={() => startMic.mutate(undefined)}
        onStop={() => action.mutate({ suffix: myTurn ? "/turns:stop" : "/turns:revoke", flush: myTurn })}
        onRequest={(cancel) => action.mutate({ suffix: "/turns:request", method: cancel ? "DELETE" : "POST" })}
        onPass={(userId) => action.mutate({ suffix: "/turns:pass", body: { to_user_id: userId }, flush: myTurn })}
      />}
      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <TabBar label={vi ? "Phòng họp" : "Meeting room"} items={tabs} value={tab} onChange={setTab} className="shrink-0 border-b border-line px-4 lg:hidden" />
        <section aria-label={t("transcript")} className={cn("min-h-0 min-w-0 flex-1 flex-col lg:flex", tab === "transcript" ? "flex" : "hidden")}>
          <RoomTranscript lines={lines} turns={snapshot?.turns ?? []} partial={recorder.partial} highlighted={highlighted} focusedLine={focusedLine}
            canEdit={canEdit} nameOf={nameOf}
            emptyText={live ? (vi ? "Lời nói sẽ hiện ở đây khi có người ghi âm" : "Speech appears here once someone records") : snapshot?.phase === "scheduled" || snapshot?.phase === "draft"
              ? (vi ? "Cuộc họp chưa bắt đầu" : "The meeting has not started")
              : (vi ? "Cuộc họp đã kết thúc" : "The meeting has ended")}
            onQuote={(order) => { setQuote(order); setTab("chat"); }}
            onHighlight={(order) => action.mutate({ suffix: "/highlights", body: { segment_order: order } })}
            onMakeTask={(line) => action.mutate({ suffix: "/action-items", body: { description: line.text.slice(0, 2000), source_segment_order: line.order } },
              { onSuccess: () => setNotice(t("task_created")) })} />
        </section>
        <aside className={cn("min-h-0 flex-1 flex-col border-line lg:flex lg:w-[424px] lg:flex-none lg:border-l xl:w-[440px]", tab === "transcript" ? "hidden" : "flex")}>
          <TabBar label={vi ? "Công cụ của phòng" : "Room tools"} items={tabs.slice(1)} value={sideTab} onChange={setTab} className="hidden shrink-0 border-b border-line px-4 lg:flex" />
          <div className="min-h-0 flex-1">
            {sideTab === "ai" && snapshot && <RoomAssistant meetingId={meetingId} canShare={canEdit} enabled={snapshot.ai_enabled}
              lines={lines} jump={jump}
              onToggle={manage ? (enabled) => action.mutate({ suffix: "", method: "PATCH", body: { ai_enabled: enabled } }) : undefined} />}
            {sideTab === "chat" && <ChatPanel messages={messages.data ?? []} userId={user?.id ?? null} canWrite={canEdit} canManage={manage} busy={action.isPending}
              quote={quotedLine} onClearQuote={() => setQuote(undefined)}
              onSend={(text, done) => action.mutate({ suffix: "/messages", body: { body: text, quote_segment_order: quote } }, { onSuccess: () => { done(); setQuote(undefined); } })}
              onDelete={(id) => action.mutate({ suffix: `/messages/${id}`, method: "DELETE" })} />}
            {sideTab === "notes" && note.data && <NotesPanel note={note.data} readOnly={!canEdit} conflict={noteConflict}
              onReload={() => { action.reset(); void note.refetch(); }}
              onSave={(value) => action.mutateAsync({ suffix: "/notes", method: "PUT", body: value }).then(() => true, () => false)} />}
            {sideTab === "agenda" && <AgendaPanel items={snapshot?.agenda ?? []} canEdit={canEdit}
              onChange={(items, done) => action.mutate({ suffix: "/agenda", method: "PUT", body: { items } }, { onSuccess: done })} />}
            {sideTab === "participants" && <PeoplePanel people={snapshot?.participants ?? []} canManage={manage}
              onAdmit={(id) => action.mutate({ suffix: `/participants/${id}:admit` })}
              onDeny={(id) => action.mutate({ suffix: `/participants/${id}:deny` })}
              onInvite={(email, done) => action.mutate({ suffix: "/participants", body: { emails: [email], role: "member" } }, { onSuccess: done })} />}
          </div>
        </aside>
      </div>
    </Card>
    <p role="status" className="sr-only">{notice}</p>
    {endOpen && <Modal title={t("end_title")} onClose={() => setEndOpen(false)}>
      <p className="text-sm text-ink-soft">{t("end_body")}</p>
      <ModalActions><Button variant="ghost" onClick={() => setEndOpen(false)}>{t("cancel")}</Button>
        <Button variant="danger" loading={action.isPending} onClick={() => action.mutate({ suffix: "/end", flush: myTurn })}>{t("end_meeting")}</Button></ModalActions>
    </Modal>}
  </div>;
}
