"use client";

import React, { useState } from "react";
import { Mic, Square } from "lucide-react";
import { StatusDot } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import type { LiveRecorder } from "@/hooks/useLiveRecorder";
import type { Participant, RecordingTurn } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { formatDuration } from "@/lib/utils";

interface RoomRecordingBarProps {
  turn: RecordingTurn | null;
  /** Everyone who may record once they consent, including the current user. */
  recorders: Participant[];
  /** Users waiting for the turn, first come first served. */
  requesterIds: string[];
  userId: string | null;
  canManage: boolean;
  canRecord: boolean;
  needsConsent: boolean;
  recorder: LiveRecorder;
  micPending: boolean;
  nameOf: (userId: string | null) => string;
  onConsent: () => void;
  onStart: (label: string) => void;
  onResumeMic: () => void;
  onStop: () => void;
  onRequest: (cancel: boolean) => void;
  onPass: (userId: string) => void;
}

/**
 * Who is recording now and the one or two actions that make sense for the viewer.
 *
 * Nobody, the host included, records before confirming consent. The recorder and the host can stop
 * or pass the turn; others ask for it. Pending requests are listed with a button that passes the
 * turn straight to that person.
 *
 * @param props - The open turn, the people, the viewer's rights and the turn actions.
 * @returns The bar under the room header.
 */
export function RoomRecordingBar({
  turn, recorders, requesterIds, userId, canManage, canRecord, needsConsent, recorder, micPending,
  nameOf, onConsent, onStart, onResumeMic, onStop, onRequest, onPass,
}: RoomRecordingBarProps) {
  const { t, locale } = useI18n();
  const vi = locale === "vi";
  const [consent, setConsent] = useState(false);
  const mine = !!turn && turn.recorder_user_id === userId;
  const controls = !!turn && (mine || canManage);
  const requested = !!userId && requesterIds.includes(userId);
  const others = recorders.filter((person) => person.user_id && person.user_id !== turn?.recorder_user_id);

  return (
    <div className="shrink-0 border-b border-line px-4 py-3 sm:px-5">
      <div className="flex min-h-9 flex-wrap items-center gap-x-4 gap-y-3">
        <div className="flex min-w-0 flex-1 basis-56 items-center gap-2.5">
          <StatusDot tone={turn ? "danger" : "neutral"} live={!!turn} />
          <p className="min-w-0 truncate text-sm">
            <span className="font-medium text-ink">
              {turn ? (mine ? t("you_recording") : `${nameOf(turn.recorder_user_id)} ${t("recording_now")}`) : t("nobody")}
            </span>
            {turn?.label && <span className="text-ink-muted"> · {turn.label}</span>}
          </p>
          {recorder.isRecording && <>
            <span className="text-sm tabular-nums text-ink-muted">{formatDuration(recorder.elapsedSeconds)}</span>
            <span role="img" aria-label={vi ? "Mức âm thanh của micro" : "Microphone level"} className="h-1.5 w-14 shrink-0 overflow-hidden rounded-full bg-line">
              <span className="block h-full rounded-full bg-success" style={{ width: `${Math.min(100, Math.sqrt(recorder.level) * 160)}%` }} />
            </span>
          </>}
          {recorder.connection === "reconnecting" && <span role="status" className="text-sm text-warning-ink">{vi ? "Đang chờ mạng" : "Waiting for network"}</span>}
        </div>

        {needsConsent && !controls ? (
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <label className="flex items-center gap-2">
              <input type="checkbox" className="h-4 w-4 accent-ink" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
              {vi ? "Tôi đồng ý ghi âm" : "I consent to recording"}
            </label>
            <Button size="sm" variant="primary" disabled={!consent} onClick={onConsent}>{vi ? "Xác nhận" : "Confirm"}</Button>
          </div>
        ) : !turn && canRecord ? (
          <form className="flex w-full gap-2 sm:w-auto" onSubmit={(event) => {
            event.preventDefault();
            onStart(String(new FormData(event.currentTarget).get("label") ?? "").trim());
          }}>
            <input name="label" aria-label={t("part_ph")} placeholder={t("part_ph")} maxLength={120}
              className="h-9 min-w-0 flex-1 rounded-full border border-line bg-white px-4 text-sm sm:w-56" />
            <Button type="submit" variant="primary"><Mic aria-hidden="true" className="h-4 w-4" />{vi ? "Ghi âm" : "Record"}</Button>
          </form>
        ) : turn && (
          <div className="flex flex-wrap items-center gap-2">
            {mine && !recorder.isRecording && (
              <Button variant="primary" loading={micPending} onClick={onResumeMic}>
                {!micPending && <Mic aria-hidden="true" className="h-4 w-4" />}{vi ? "Bật micro" : "Turn on mic"}
              </Button>
            )}
            {controls && others.length > 0 && (
              <select aria-label={t("pass_turn")} value="" onChange={(event) => { if (event.target.value) onPass(event.target.value); }}
                className="h-9 max-w-40 cursor-pointer rounded-full border border-line bg-white px-3 text-sm font-medium">
                <option value="">{t("pass_turn")}</option>
                {others.map((person) => <option key={person.id} value={person.user_id ?? ""} disabled={!person.consent_at}>
                    {person.display_name || person.email}{person.consent_at ? "" : vi ? " (chưa đồng ý ghi âm)" : " (no consent yet)"}
                  </option>)}
              </select>
            )}
            {controls && <Button onClick={onStop}><Square aria-hidden="true" className="h-3 w-3 fill-current" />{t("stop")}</Button>}
            {!mine && !canManage && canRecord && (
              <Button variant={requested ? "secondary" : "primary"} onClick={() => onRequest(requested)}>
                {requested ? (vi ? "Hủy xin lượt" : "Cancel request") : t("request_turn")}
              </Button>
            )}
          </div>
        )}
      </div>

      {controls && requesterIds.length > 0 && (
        <ul className="mt-2 flex flex-wrap gap-2">
          {requesterIds.map((id) => (
            <li key={id} className="flex items-center gap-2 rounded-full bg-warning-soft py-1 pl-3.5 pr-1 text-[13px] text-warning-ink">
              {nameOf(id)} {vi ? "xin lượt" : "wants to record"}
              <Button size="sm" className="h-7 px-3" onClick={() => onPass(id)}>{t("pass_turn")}</Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
