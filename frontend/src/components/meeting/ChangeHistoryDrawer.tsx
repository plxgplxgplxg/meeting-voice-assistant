"use client";

import React, { useState } from "react";
import { Bot, ChevronDown, ChevronRight, Undo2, User } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Sheet } from "@/components/ui/Sheet";
import { Spinner } from "@/components/ui/Spinner";
import { useChangeSetDetail, useChangeSets } from "@/hooks/useChangeSets";
import { getErrorMessage } from "@/lib/api";
import type { ChangeSetSummary, SegmentDiff } from "@/types/api";

interface ChangeHistoryDrawerProps {
  meetingId: string;
  onClose: () => void;
  canEdit: boolean;
}

const ACTOR_LABELS: Record<ChangeSetSummary["actor_type"], string> = {
  user: "Người dùng",
  agent: "Trợ lý",
  system: "Hệ thống",
};

function isNoopUpdate(change: SegmentDiff): boolean {
  return (
    change.op === "update" &&
    change.before !== null &&
    change.after !== null &&
    change.before.content === change.after.content &&
    change.before.speaker_label === change.after.speaker_label
  );
}

function DiffLines({ meetingId, changeSetId }: { meetingId: string; changeSetId: string }) {
  const { data, isLoading, error } = useChangeSetDetail(meetingId, changeSetId);

  if (isLoading) return <Spinner className="text-ink-muted" />;
  if (error) {
    return <p className="text-[13px] text-danger-ink">{getErrorMessage(error, "Không thể tải chi tiết.")}</p>;
  }
  const changes = (data?.changes ?? []).filter((change) => !isNoopUpdate(change));
  return (
    <ul className="space-y-2">
      {changes.map((change) => (
        <li key={change.segment_id} className="space-y-1 text-[13px]">
          {change.before && (
            <p className="rounded-lg bg-danger-soft px-2.5 py-1.5 text-danger-ink">
              {change.before.speaker_label}: {change.before.content}
            </p>
          )}
          {change.after && (
            <p className="rounded-lg bg-success-soft px-2.5 py-1.5 text-success-ink">
              {change.after.speaker_label}: {change.after.content}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}

/**
 * Right-hand drawer listing every transcript change, by people and by the assistant.
 *
 * Each entry expands to the before and after of the segments it touched and can be undone
 * (editors only). Undoing is itself recorded as a new change. Mount it only while open.
 *
 * @param props - Meeting identifier, close callback and whether the viewer can edit.
 * @returns The drawer.
 */
export function ChangeHistoryDrawer({ meetingId, onClose, canEdit }: ChangeHistoryDrawerProps) {
  const { entries, isLoading, error, revert } = useChangeSets(meetingId, true);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [revertError, setRevertError] = useState<string | null>(null);

  const handleRevert = (changeSetId: string): void => {
    setRevertError(null);
    revert.mutate(changeSetId, {
      onError: (err) => setRevertError(getErrorMessage(err, "Không thể hoàn tác thay đổi này.")),
    });
  };

  return (
    <Sheet title="Lịch Sử Thay Đổi" onClose={onClose}>
      <div className="space-y-2.5">
        {isLoading && <Spinner className="text-ink-muted" />}
        {error && <p className="text-sm text-danger-ink">Không thể tải lịch sử. {getErrorMessage(error, "")}</p>}
        {!isLoading && !error && entries.length === 0 && (
          <p className="text-sm text-ink-muted">Chưa có thay đổi nào</p>
        )}
        {revertError && <p className="text-[13px] font-medium text-danger-ink">{revertError}</p>}

        {entries.map((entry) => {
          const isOpen = expanded === entry.id;
          const isRevert = entry.reverts_change_set_id !== null;
          return (
            <div key={entry.id} className="row-auto space-y-2 rounded-xl bg-white p-3 shadow-hairline">
              <button
                type="button"
                onClick={() => setExpanded(isOpen ? null : entry.id)}
                className="flex w-full items-start gap-2 text-left"
              >
                {isOpen ? (
                  <ChevronDown aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-ink-muted" />
                ) : (
                  <ChevronRight aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-ink-muted" />
                )}
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2 text-[13px] font-medium text-ink-soft">
                    {entry.actor_type === "agent" ? (
                      <Bot aria-hidden="true" className="h-3.5 w-3.5" />
                    ) : (
                      <User aria-hidden="true" className="h-3.5 w-3.5" />
                    )}
                    <span>{ACTOR_LABELS[entry.actor_type]}</span>
                    <span className="font-normal text-ink-muted">#{entry.revision}</span>
                    {isRevert && <Badge>Hoàn tác</Badge>}
                    {entry.reverted && <Badge tone="warning">Đã hoàn tác</Badge>}
                  </div>
                  <p className="mt-0.5 break-words text-sm text-ink">{entry.summary}</p>
                  <p className="mt-0.5 text-xs text-ink-muted">
                    {new Date(entry.created_at).toLocaleString("vi-VN")}
                  </p>
                </div>
              </button>

              {isOpen && <DiffLines meetingId={meetingId} changeSetId={entry.id} />}

              {canEdit && !entry.reverted && !isRevert && (
                <Button size="sm" onClick={() => handleRevert(entry.id)} disabled={revert.isPending}>
                  <Undo2 aria-hidden="true" className="h-3.5 w-3.5" />
                  <span>Hoàn tác</span>
                </Button>
              )}
            </div>
          );
        })}
      </div>
    </Sheet>
  );
}
