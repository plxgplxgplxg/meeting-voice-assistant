"use client";

import React, { useState, type FormEvent } from "react";
import { Send, Trash2, X } from "lucide-react";
import { Badge, StatusDot } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import type { AgendaLine, Participant, RoomMessage, RoomNote } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { cn } from "@/lib/utils";

const FIELD = "min-w-0 flex-1 rounded-full border border-line bg-white px-4 py-2 text-sm";

/** Text of a single-line form field, trimmed. */
function fieldValue(form: HTMLFormElement, name: string): string {
  return String(new FormData(form).get(name) ?? "").trim();
}

/** Scrollable body with a form pinned under it, shared by the side panels of the room. */
export function PanelFrame({ children, footer }: { children: React.ReactNode; footer?: React.ReactNode }) {
  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto p-4">{children}</div>
      {footer && <div className="shrink-0 border-t border-line p-3">{footer}</div>}
    </div>
  );
}

interface ChatPanelProps {
  messages: RoomMessage[];
  userId: string | null;
  canWrite: boolean;
  canManage: boolean;
  busy: boolean;
  /** Text of the transcript line being quoted, or null. */
  quote: string | null;
  onClearQuote: () => void;
  onSend: (body: string, done: () => void) => void;
  onDelete: (id: string) => void;
}

/**
 * Messages everyone in the room can read, with an optional quoted transcript line.
 *
 * @param props - Messages, the viewer's rights and the send and delete actions.
 * @returns The chat panel.
 */
export function ChatPanel({ messages, userId, canWrite, canManage, busy, quote, onClearQuote, onSend, onDelete }: ChatPanelProps) {
  const { t, locale } = useI18n();
  const submit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    const form = event.currentTarget;
    const body = fieldValue(form, "body");
    if (body) onSend(body, () => form.reset());
  };
  return (
    <PanelFrame footer={canWrite && (
      <form onSubmit={submit} className="space-y-2">
        {quote !== null && (
          <div className="flex items-start gap-2 rounded-xl bg-surface px-3 py-2 text-[13px] text-ink-soft">
            <p className="line-clamp-2 flex-1">{quote}</p>
            <button type="button" onClick={onClearQuote} aria-label={t("cancel")} className="p-0.5"><X aria-hidden="true" className="h-3.5 w-3.5" /></button>
          </div>
        )}
        <div className="flex gap-2">
          <input className={FIELD} name="body" aria-label={t("msg_ph")} placeholder={t("msg_ph")} required maxLength={2000} autoComplete="off" />
          <Button type="submit" variant="primary" size="icon" loading={busy} aria-label={t("send")}>{!busy && <Send aria-hidden="true" className="h-4 w-4" />}</Button>
        </div>
      </form>
    )}>
      {messages.length === 0 && <p className="py-8 text-center text-sm text-ink-muted">{locale === "vi" ? "Chưa có tin nhắn" : "No messages yet"}</p>}
      <ol className="space-y-4">
        {messages.map((message) => (
          <li key={message.id} className="group">
            <div className="flex items-center justify-between gap-2">
              <p className="text-[13px] font-medium text-ink">
                {message.kind === "ai" ? `${t("ai")}, ${message.asked_by_name ?? ""} ${locale === "vi" ? "hỏi" : "asked"}` : message.author_name}
              </p>
              {(canManage || message.author_id === userId) && (
                <button type="button" onClick={() => onDelete(message.id)} aria-label={t("discard")} title={t("discard")}
                  className="p-1 text-ink-muted opacity-0 hover:text-danger-ink focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-60">
                  <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
            {message.quote_text && <blockquote className="my-1 line-clamp-2 border-l-2 border-line-strong pl-2.5 text-[13px] text-ink-muted">{message.quote_text}</blockquote>}
            <p className="break-words text-sm leading-relaxed text-ink">{message.body}</p>
          </li>
        ))}
      </ol>
    </PanelFrame>
  );
}

interface NotesPanelProps {
  note: RoomNote;
  readOnly: boolean;
  conflict: boolean;
  onSave: (note: RoomNote) => Promise<boolean>;
  onReload: () => void;
}

/**
 * Shared note of the meeting, saved as a whole with a version check.
 *
 * @param props - The stored note, whether it can be edited and the save and reload actions.
 * @returns The note editor.
 */
export function NotesPanel({ note, readOnly, conflict, onSave, onReload }: NotesPanelProps) {
  const { t, locale } = useI18n();
  const vi = locale === "vi";
  const [edit, setEdit] = useState<RoomNote>();
  const value = edit ?? note;
  return (
    <form className="flex h-full flex-col" onSubmit={(event) => {
      event.preventDefault();
      void onSave(value).then((saved) => { if (saved) setEdit(undefined); });
    }}>
      <textarea className="min-h-0 w-full flex-1 resize-none bg-transparent p-4 text-sm leading-relaxed outline-none" readOnly={readOnly} maxLength={100000}
        aria-label={t("notes")} placeholder={readOnly ? "" : (vi ? "Ghi chú chung của cả phòng" : "Notes shared with the room")}
        value={value.content} onChange={(event) => setEdit({ ...value, content: event.target.value })} />
      {!readOnly && (
        <div className="flex shrink-0 items-center justify-end gap-3 border-t border-line p-3">
          {conflict ? <>
            <p role="alert" className="mr-auto text-[13px] text-warning-ink">{vi ? "Ghi chú đã được cập nhật ở máy khác." : "Someone else updated this note."}</p>
            <Button onClick={() => { setEdit(undefined); onReload(); }}>{vi ? "Lấy bản mới" : "Load latest"}</Button>
          </> : <Button type="submit" variant="primary" disabled={!edit}>{edit ? (vi ? "Lưu" : "Save") : (vi ? "Đã lưu" : "Saved")}</Button>}
        </div>
      )}
    </form>
  );
}

/**
 * Agenda as a checklist; ticking a line marks it as covered.
 *
 * @param props - Agenda lines, whether they can be edited and the handler that replaces the agenda.
 * @returns The agenda panel.
 */
export function AgendaPanel({ items, canEdit, onChange }: {
  items: AgendaLine[];
  canEdit: boolean;
  onChange: (items: Pick<AgendaLine, "title" | "state">[], done?: () => void) => void;
}) {
  const { t, locale } = useI18n();
  return (
    <PanelFrame footer={canEdit && (
      <form className="flex gap-2" onSubmit={(event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const title = fieldValue(form, "title");
        if (title) onChange([...items, { title, state: "next" }], () => form.reset());
      }}>
        <input className={FIELD} name="title" aria-label={t("agenda")} placeholder={locale === "vi" ? "Thêm mục" : "Add an item"} required maxLength={300} autoComplete="off" />
        <Button type="submit">{locale === "vi" ? "Thêm" : "Add"}</Button>
      </form>
    )}>
      {items.length === 0 && <p className="py-8 text-center text-sm text-ink-muted">{locale === "vi" ? "Chưa có chương trình" : "No agenda yet"}</p>}
      <ol className="space-y-1">
        {items.map((item) => (
          <li key={item.id}>
            <label className="flex items-start gap-3 rounded-lg px-2 py-2 text-sm hover:bg-surface/70">
              <input type="checkbox" className="mt-0.5 h-4 w-4 accent-ink" disabled={!canEdit} checked={item.state === "done"}
                onChange={(event) => onChange(items.map((line) => line.id === item.id ? { ...line, state: event.target.checked ? "done" : "next" } : line))} />
              <span className={cn(item.state === "done" && "text-ink-muted line-through")}>{item.title}</span>
            </label>
          </li>
        ))}
      </ol>
    </PanelFrame>
  );
}

const STATUS_VI: Record<string, string> = { invited: "Đã mời", requested: "Chờ duyệt", declined: "Đã từ chối", left: "Đã rời" };

/**
 * People of the meeting: who waits for admission first, then who is in the room.
 *
 * @param props - Participants, the host's admit, deny and invite actions.
 * @returns The people panel.
 */
export function PeoplePanel({ people, canManage, onAdmit, onDeny, onInvite }: {
  people: Participant[];
  canManage: boolean;
  onAdmit: (id: string) => void;
  onDeny: (id: string) => void;
  onInvite: (email: string, done: () => void) => void;
}) {
  const { t, locale } = useI18n();
  const vi = locale === "vi";
  const ordered = [...people].sort((a, b) => Number(b.status === "requested") - Number(a.status === "requested") || Number(b.online) - Number(a.online));
  return (
    <PanelFrame footer={canManage && (
      <form className="flex gap-2" onSubmit={(event) => {
        event.preventDefault();
        const form = event.currentTarget;
        onInvite(fieldValue(form, "email"), () => form.reset());
      }}>
        <input className={FIELD} type="email" name="email" required aria-label={t("email")} placeholder={vi ? "Email người cần mời" : "Email to invite"} />
        <Button type="submit">{t("invite")}</Button>
      </form>
    )}>
      <ul className="space-y-1">
        {ordered.map((person) => (
          <li key={person.id} className="flex min-h-11 flex-wrap items-center gap-2.5 px-2 py-1.5 text-sm">
            <StatusDot tone={person.online ? "success" : "neutral"} />
            <span className="min-w-0 flex-1 truncate font-medium text-ink">{person.display_name || person.email}</span>
            {person.role === "host" && <Badge>{t("host")}</Badge>}
            {person.role === "viewer" && <Badge>{vi ? "Chỉ xem" : "Viewer"}</Badge>}
            {person.status !== "joined" && <span className="text-[13px] text-ink-muted">{vi ? STATUS_VI[person.status] ?? person.status : person.status}</span>}
            {canManage && person.status === "requested" && <>
              <Button size="sm" variant="primary" onClick={() => onAdmit(person.id)}>{vi ? "Cho vào" : "Admit"}</Button>
              <Button size="sm" variant="ghost" onClick={() => onDeny(person.id)}>{vi ? "Từ chối" : "Deny"}</Button>
            </>}
          </li>
        ))}
      </ul>
    </PanelFrame>
  );
}
