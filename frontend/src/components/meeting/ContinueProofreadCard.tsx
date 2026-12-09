"use client";

import React from "react";
import { ScanSearch, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { buildContinueMessage, describeRange, type UncheckedRange } from "@/lib/proposal-followup";

interface ContinueProofreadCardProps {
  ranges: UncheckedRange[];
  disabled: boolean;
  onContinue: (message: string) => void;
  onDismiss: () => void;
}

/**
 * Offer to check the stretches of transcript an earlier proofreading pass could not cover.
 *
 * Each range has its own button, so the user continues with one click and types nothing; the
 * click sends an ordinary assistant message and the result comes back as a new proposal to review.
 *
 * @param props - The unchecked ranges, whether the assistant is busy and the callbacks.
 * @returns The card.
 */
export function ContinueProofreadCard({ ranges, disabled, onContinue, onDismiss }: ContinueProofreadCardProps) {
  const segments = ranges.reduce((sum, range) => sum + range.segments, 0);
  return (
    <div className="space-y-3 rounded-2xl bg-surface p-3.5" data-testid="continue-proofread">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-medium text-ink">
          <ScanSearch aria-hidden="true" className="h-4 w-4 text-ink-muted" />
          <span>Còn {segments} đoạn chưa soát</span>
        </div>
        <button
          type="button"
          aria-label="Bỏ qua phần chưa soát"
          onClick={onDismiss}
          className="rounded-full p-1 text-ink-muted hover:bg-white hover:text-ink"
        >
          <X aria-hidden="true" className="h-3.5 w-3.5" />
        </button>
      </div>
      <p className="text-[13px] text-ink-soft">Trợ lý chưa kiểm tra được các đoạn sau. Bấm để soát tiếp.</p>
      <ul className="space-y-2">
        {ranges.map((range) => (
          <li
            key={`${range.from_time}-${range.to_time}`}
            className="flex items-center justify-between gap-2 rounded-xl bg-white px-3 py-2 shadow-hairline"
          >
            <span className="min-w-0 text-[13px] text-ink">
              <span className="font-medium tabular-nums">{describeRange(range)}</span>
              <span className="text-ink-muted"> · {range.segments} đoạn</span>
            </span>
            <Button size="sm" variant="primary" disabled={disabled} onClick={() => onContinue(buildContinueMessage(range))}>
              Soát tiếp
            </Button>
          </li>
        ))}
      </ul>
    </div>
  );
}
