"use client";

import React from "react";
import Link from "next/link";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button, buttonStyles } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getErrorMessage } from "@/lib/api";
import { mutateJson } from "@/lib/api/meeting-centric";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { Meeting } from "@/types/api";
import { MeetingBrief } from "./BriefDialog";

/**
 * Page of a meeting that has not started: when it is, who is invited and what to prepare.
 *
 * @param props - The draft or scheduled meeting.
 * @returns The meeting card with the enter button and the brief.
 */
export function UpcomingMeeting({ meeting }: { meeting: Meeting }) {
  const { t, locale } = useI18n();
  const queries = useQueryClient();
  const cancel = useMutation({
    mutationFn: () => mutateJson(`/meetings/${meeting.id}/cancel`, "POST"),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["meeting", meeting.id] }),
  });
  const people = meeting.participants ?? [];
  const start = meeting.scheduled_start
    ? new Intl.DateTimeFormat(locale === "vi" ? "vi-VN" : "en", { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })
      .format(new Date(meeting.scheduled_start))
    : null;
  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <h2 className="text-xl font-semibold tracking-tight text-ink">{meeting.title}</h2>
            {start && <p className="mt-1 text-sm text-ink-soft first-letter:uppercase">{start}</p>}
          </div>
          <Link href={`/meetings/${meeting.id}/room`} className={buttonStyles({ variant: "primary" })}>{t("join")}</Link>
        </div>
        {(people.length > 0 || meeting.join_code) && (
          <dl className="mt-5 grid gap-4 border-t border-line pt-4 text-sm sm:grid-cols-[1fr_auto]">
            <div>
              <dt className="text-ink-muted">{t("participants")}</dt>
              <dd className="mt-1 text-ink">{people.map((person) => person.display_name || person.email).join(", ")}</dd>
            </div>
            {meeting.join_code && <div>
              <dt className="text-ink-muted">{locale === "vi" ? "Mã vào phòng" : "Meeting code"}</dt>
              <dd className="mt-1 font-mono text-ink">{meeting.join_code}</dd>
            </div>}
          </dl>
        )}
      </Card>
      <Card>
        <h2 className="mb-4 text-base font-semibold text-ink">{t("prep")}</h2>
        <MeetingBrief meetingId={meeting.id} editable={meeting.my_permission !== "view"} />
      </Card>
      {meeting.my_permission === "manage" && meeting.phase === "scheduled" && (
        <div className="flex flex-wrap items-center justify-end gap-3">
          {cancel.error && <p role="alert" className="text-sm text-danger-ink">{getErrorMessage(cancel.error, t("cancel"))}</p>}
          <Button variant="ghost" loading={cancel.isPending} onClick={() => cancel.mutate()}>{locale === "vi" ? "Hủy cuộc họp" : "Cancel meeting"}</Button>
        </div>
      )}
    </div>
  );
}
