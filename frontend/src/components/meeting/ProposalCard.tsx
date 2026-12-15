"use client";

import React, { useMemo, useState } from "react";
import { Check, FileText, ListTodo, Pencil, RefreshCw, X } from "lucide-react";
import { MeetingProposalCard, isMeetingProposal } from "@/components/meeting-centric/MeetingProposalCard";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { TextArea } from "@/components/ui/Field";
import { cn } from "@/lib/utils";
import { buildEditedOperations } from "@/lib/proposal-edits";
import type {
  ActionItemDiff,
  AgentAction,
  ApproveActionInput,
  SegmentDiff,
} from "@/types/api";

const VISIBLE_CHANGES = 6;

const KIND_LABELS = {
  transcript_ops: { label: "Sửa transcript", icon: FileText },
  transcript_ops_batch: { label: "Sửa transcript hàng loạt", icon: FileText },
  action_item_ops: { label: "Việc cần làm", icon: ListTodo },
  summary_regenerate: { label: "Tạo lại tóm tắt", icon: RefreshCw },
};

interface ProposalCardProps {
  proposal: AgentAction;
  busy: boolean;
  error: string | null;
  onApprove: (actionId: string, edits?: ApproveActionInput) => void;
  onReject: (actionId: string) => void;
  onReview?: (itemIds: string[], channels: { email: boolean; gcal: boolean }) => void;
}

function isSegmentDiff(change: SegmentDiff | ActionItemDiff): change is SegmentDiff {
  return "segment_id" in change;
}

function SegmentChange({
  change,
  editing,
  draft,
  onDraft,
  kept,
  onToggleKeep,
}: {
  change: SegmentDiff;
  editing: boolean;
  draft: string;
  onDraft: (value: string) => void;
  kept: boolean;
  onToggleKeep: () => void;
}) {
  const before = change.before;
  const after = change.after;
  const renamed =
    before && after && before.speaker_label !== after.speaker_label
      ? `${before.speaker_label} → ${after.speaker_label}`
      : (after ?? before)?.speaker_label;

  return (
    <li className="space-y-1.5 rounded-xl bg-white p-3 text-sm shadow-hairline">
      <div className="text-[13px] font-medium text-ink-muted">{renamed}</div>
      {before && (
        <p
          className={cn(
            "rounded-lg bg-danger-soft px-2.5 py-1.5 text-danger-ink",
            change.op === "delete" && !kept && "opacity-50",
            change.op === "update" && "line-through decoration-danger-line"
          )}
        >
          {before.content}
        </p>
      )}
      {after && !editing && (
        <p className="rounded-lg bg-success-soft px-2.5 py-1.5 text-success-ink">{after.content}</p>
      )}
      {after && editing && change.op === "update" && (
        <TextArea value={draft} onChange={(event) => onDraft(event.target.value)} rows={2} />
      )}
      {editing && change.op === "delete" && (
        <label className="flex items-center gap-2 text-[13px] text-ink-soft">
          <input type="checkbox" checked={kept} onChange={onToggleKeep} className="accent-ink" />
          <span>Xóa đoạn này</span>
        </label>
      )}
    </li>
  );
}

function ActionItemChange({ change }: { change: ActionItemDiff }) {
  const marks = { create: "+", update: "~", delete: "−" } as const;
  const text = (change.after ?? change.before)?.description ?? "";
  const assignee = (change.after ?? change.before)?.assignee;
  return (
    <li className="flex gap-2 rounded-xl bg-white p-3 text-sm shadow-hairline">
      <span className="w-3 shrink-0 font-medium text-ink-muted">{marks[change.op]}</span>
      <span className="text-ink-soft">
        {text}
        {assignee ? <span className="text-ink-muted"> ({assignee})</span> : null}
      </span>
    </li>
  );
}

/**
 * One assistant proposal with a before/after view and Approve, Edit and Reject.
 *
 * Nothing is applied until the user approves. Edit lets the user change the new text of
 * each updated segment, or keep a segment that was going to be deleted, before approving.
 *
 * @param props - The proposal, its pending state and decision callbacks.
 * @returns The proposal card.
 */
export function ProposalCard(props: ProposalCardProps) {
  if (isMeetingProposal(props.proposal.kind)) {
    return <MeetingProposalCard proposal={props.proposal} onReview={props.onReview} />;
  }
  return <TranscriptProposalCard {...props} />;
}

function TranscriptProposalCard({ proposal, busy, error, onApprove, onReject }: ProposalCardProps) {
  const kind = isMeetingProposal(proposal.kind) ? "summary_regenerate" : proposal.kind;
  const { label, icon: Icon } = KIND_LABELS[kind];
  const [showAll, setShowAll] = useState(false);
  const [editing, setEditing] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [kept, setKept] = useState<Set<string>>(new Set());

  const changes = useMemo(() => {
    const raw = proposal.preview.changes ?? [];
    return proposal.kind === "transcript_ops"
      ? (raw as SegmentDiff[]).filter((change) => !change.order_only)
      : raw;
  }, [proposal]);

  const segmentChanges = changes.filter(isSegmentDiff);
  const hasRedaction = Array.isArray(proposal.payload.operations) && proposal.payload.operations.some(
    (operation: unknown) => typeof operation === "object" && operation !== null
      && "op" in operation && operation.op === "redact"
  );
  const canEdit =
    proposal.kind === "transcript_ops" &&
    !hasRedaction &&
    segmentChanges.length > 0 &&
    segmentChanges.every((change) => change.op !== "insert");
  const visible = showAll ? changes : changes.slice(0, VISIBLE_CHANGES);

  const startEditing = (): void => {
    setDrafts(
      Object.fromEntries(
        segmentChanges
          .filter((change) => change.op === "update" && change.after)
          .map((change) => [change.segment_id, change.after?.content ?? ""])
      )
    );
    setKept(new Set(segmentChanges.filter((c) => c.op === "delete").map((c) => c.segment_id)));
    setEditing(true);
  };

  const editedOperations = editing ? buildEditedOperations(segmentChanges, drafts, kept) : [];

  return (
    <div className="space-y-3 rounded-2xl bg-surface p-3.5">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-medium text-ink">
          <Icon aria-hidden="true" className="h-4 w-4 text-ink-muted" />
          <span>{label}</span>
        </div>
        <Badge tone="warning">Chờ duyệt</Badge>
      </div>

      {hasRedaction && (
        <p className="text-xs text-ink-soft">
          Kiểm tra các đoạn liên quan trước khi duyệt hoặc chia sẻ; kết quả tự động có thể bỏ sót.
        </p>
      )}

      {changes.length > 0 && (
        <ul className="space-y-2">
          {visible.map((change, index) =>
            isSegmentDiff(change) ? (
              <SegmentChange
                key={`${change.segment_id}-${index}`}
                change={change}
                editing={editing}
                draft={drafts[change.segment_id] ?? ""}
                onDraft={(value) => setDrafts((d) => ({ ...d, [change.segment_id]: value }))}
                kept={kept.has(change.segment_id)}
                onToggleKeep={() =>
                  setKept((current) => {
                    const next = new Set(current);
                    if (next.has(change.segment_id)) next.delete(change.segment_id);
                    else next.add(change.segment_id);
                    return next;
                  })
                }
              />
            ) : (
              <ActionItemChange key={index} change={change} />
            )
          )}
        </ul>
      )}

      {changes.length > VISIBLE_CHANGES && (
        <button
          type="button"
          onClick={() => setShowAll((value) => !value)}
          className="text-[13px] font-medium text-ink underline underline-offset-2"
        >
          {showAll ? "Thu gọn" : `Xem thêm (${changes.length - VISIBLE_CHANGES})`}
        </button>
      )}

      {error && <Alert>{error}</Alert>}

      <div className="flex flex-wrap items-center gap-2">
        <Button
          variant="primary"
          size="sm"
          loading={busy}
          onClick={() =>
            onApprove(proposal.id, editing ? { operations: editedOperations } : undefined)
          }
          disabled={editing && editedOperations.length === 0}
        >
          {!busy && <Check aria-hidden="true" className="h-3.5 w-3.5" />}
          <span>{editing ? "Duyệt bản sửa" : "Duyệt"}</span>
        </Button>
        {canEdit && !editing && (
          <Button size="sm" onClick={startEditing} disabled={busy}>
            <Pencil aria-hidden="true" className="h-3.5 w-3.5" />
            <span>Sửa</span>
          </Button>
        )}
        {editing && (
          <Button size="sm" onClick={() => setEditing(false)}>
            Hủy sửa
          </Button>
        )}
        <Button variant="danger-outline" size="sm" onClick={() => onReject(proposal.id)} disabled={busy}>
          <X aria-hidden="true" className="h-3.5 w-3.5" />
          <span>Từ chối</span>
        </Button>
      </div>
    </div>
  );
}
