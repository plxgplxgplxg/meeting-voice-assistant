import React, { type ReactNode } from "react";
import type { LucideIcon } from "lucide-react";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  action?: ReactNode;
}

/**
 * Centered placeholder for lists without content.
 *
 * @param props - Icon, short noun-phrase title and an optional call to action.
 * @returns The empty state block.
 */
export function EmptyState({ icon: Icon, title, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center gap-4 rounded-2xl border border-dashed border-line-strong bg-white px-6 py-16 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-surface text-ink-muted">
        <Icon aria-hidden="true" className="h-5 w-5" />
      </span>
      <h3 className="text-sm font-medium text-ink">{title}</h3>
      {action}
    </div>
  );
}
