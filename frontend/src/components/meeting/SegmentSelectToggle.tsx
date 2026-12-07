"use client";

import React from "react";
import { Check, Plus } from "lucide-react";
import { cn } from "@/lib/utils";

interface SegmentSelectToggleProps {
  selected: boolean;
  /** Short description of the segment, used by screen readers. */
  label: string;
  onToggle: () => void;
}

/**
 * Button that adds a transcript row to the assistant's context, or removes it again.
 *
 * Unselected it is a plus that appears when the row is hovered or focused (always visible on touch
 * screens); selected it is a ticked box that stays visible so the choice is never hidden.
 *
 * @param props - Whether the row is selected, a label for it and the toggle callback.
 * @returns The toggle button.
 */
export function SegmentSelectToggle({ selected, label, onToggle }: SegmentSelectToggleProps) {
  return (
    <button
      type="button"
      role="checkbox"
      aria-checked={selected}
      aria-label={`${selected ? "Bỏ chọn" : "Chọn"} ${label}`}
      title={selected ? "Bỏ khỏi ngữ cảnh trợ lý" : "Thêm vào ngữ cảnh trợ lý"}
      data-testid="segment-select"
      onClick={onToggle}
      className={cn(
        "flex h-5 w-5 shrink-0 items-center justify-center rounded border transition-all",
        selected
          ? "border-brand bg-brand text-white"
          : "border-line-strong bg-white text-ink-muted opacity-0 hover:border-brand hover:bg-brand-light hover:text-brand focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-70"
      )}
    >
      {selected ? <Check aria-hidden="true" className="h-3 w-3" strokeWidth={3} /> : <Plus aria-hidden="true" className="h-3 w-3" />}
    </button>
  );
}
