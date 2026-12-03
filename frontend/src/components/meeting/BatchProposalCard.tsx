"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, ChevronLeft, ChevronRight, FileText, X } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { getErrorMessage } from "@/lib/api";
import { getProposalPage } from "@/lib/api/assistant";
import { operationIndexesForSegments, pageCount, type ProposedOperation } from "@/lib/proposal-pages";
import type { AgentAction, ApproveActionInput } from "@/types/api";

interface BatchProposalCardProps {
  meetingId: string;
  proposal: AgentAction;
  busy: boolean;
  error: string | null;
  onApprove: (actionId: string, edits?: ApproveActionInput) => void;
  onReject: (actionId: string) => void;
}

const DEFAULT_PAGE_SIZE = 50;

/**
 * A large transcript proposal (for example proofreading the whole transcript) shown page by page.
 *
 * The before and after text of up to 50 segments is loaded per page. The user can approve every
 * change at once, or, when each operation touches one segment, only the changes on the current page.
 *
 * @param props - The proposal, the meeting it belongs to, its pending state and decision callbacks.
 * @returns The proposal card.
 */
export function BatchProposalCard({ meetingId, proposal, busy, error, onApprove, onReject }: BatchProposalCardProps) {
  const [page, setPage] = useState(0);
  const total = proposal.preview.segments_changed ?? 0;
  const pages = proposal.preview.pages ?? pageCount(total, proposal.preview.page_size ?? DEFAULT_PAGE_SIZE);
  const operations = (proposal.payload.operations as ProposedOperation[] | undefined) ?? [];

  const preview = useQuery({
    queryKey: ["agent-action-preview", proposal.id, page],
    queryFn: () => getProposalPage(meetingId, proposal.id, page),
    staleTime: 60_000,
  });

  const pageSegmentIds = (preview.data?.changes ?? []).map((change) => change.segment_id);
  const pageIndexes = operationIndexesForSegments(operations, pageSegmentIds);
  const canApprovePage = pages > 1 && pageIndexes !== null && pageIndexes.length > 0;

  return (
    <div className="space-y-3 rounded-2xl bg-surface p-3.5" data-testid="batch-proposal">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-medium text-ink">
          <FileText aria-hidden="true" className="h-4 w-4 text-ink-muted" />
          <span>Sửa transcript hàng loạt ({total} thay đổi)</span>
        </div>
        <Badge tone="warning">Chờ duyệt</Badge>
      </div>

      <p className="text-[13px] text-ink-soft">
        {proposal.preview.summary ?? "Đề xuất thay đổi nhiều đoạn."} Ảnh hưởng {total} đoạn
        {proposal.preview.operations ? `, ${proposal.preview.operations} thao tác` : ""}.
      </p>

      {preview.isLoading && (
        <div className="flex justify-center py-3 text-ink-muted">
          <Spinner className="h-4 w-4" />
        </div>
      )}
      {preview.isError && <Alert>{getErrorMessage(preview.error, "Không thể tải bản xem trước.")}</Alert>}

      {preview.data && (
        <ul className="max-h-72 space-y-2 overflow-y-auto" aria-label={`Trang ${page + 1} trên ${pages}`}>
          {preview.data.changes.map((change) => (
            <li key={change.segment_id} className="space-y-1.5 rounded-xl bg-white p-3 text-sm shadow-hairline">
              <div className="text-[13px] font-medium text-ink-muted">{(change.after ?? change.before)?.speaker_label}</div>
              {change.before && (
                <p className="rounded-lg bg-danger-soft px-2.5 py-1.5 text-danger-ink line-through decoration-danger-line">
                  {change.before.content}
                </p>
              )}
              {change.after && (
                <p className="rounded-lg bg-success-soft px-2.5 py-1.5 text-success-ink">{change.after.content}</p>
              )}
            </li>
          ))}
        </ul>
      )}

      {pages > 1 && (
        <div className="flex items-center justify-between gap-2 text-[13px] text-ink-soft">
          <Button size="sm" onClick={() => setPage((value) => Math.max(0, value - 1))} disabled={page === 0 || busy} aria-label="Trang trước">
            <ChevronLeft aria-hidden="true" className="h-3.5 w-3.5" />
          </Button>
          <span>
            Trang {page + 1} / {pages}
          </span>
          <Button size="sm" onClick={() => setPage((value) => Math.min(pages - 1, value + 1))} disabled={page >= pages - 1 || busy} aria-label="Trang sau">
            <ChevronRight aria-hidden="true" className="h-3.5 w-3.5" />
          </Button>
        </div>
      )}

      {error && <Alert>{error}</Alert>}

      <div className="flex flex-wrap items-center gap-2">
        <Button variant="primary" size="sm" loading={busy} onClick={() => onApprove(proposal.id)}>
          {!busy && <Check aria-hidden="true" className="h-3.5 w-3.5" />}
          <span>{pages > 1 ? "Duyệt tất cả" : "Duyệt"}</span>
        </Button>
        {canApprovePage && pageIndexes && (
          <Button size="sm" disabled={busy} onClick={() => onApprove(proposal.id, { operation_indexes: pageIndexes })}>
            <span>Duyệt trang này</span>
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
