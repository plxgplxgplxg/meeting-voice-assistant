import React, { type ReactNode } from "react";
import { cn } from "@/lib/utils";

interface PageHeaderProps {
  title: ReactNode;
  leading?: ReactNode;
  meta?: ReactNode;
  actions?: ReactNode;
  className?: string;
}

/**
 * Title row shared by every page: optional leading control, light-weight title, metadata
 * line and trailing actions.
 *
 * @param props - Title, optional ``leading`` (selector or back link), ``meta`` and ``actions``.
 * @returns The header block.
 */
export function PageHeader({ title, leading, meta, actions, className }: PageHeaderProps) {
  return (
    <div className={cn("flex flex-wrap items-center justify-between gap-4", className)}>
      <div className="flex min-w-0 items-center gap-3">
        {leading}
        <div className="min-w-0">
          {typeof title === "string" ? (
            <h1 className="truncate text-2xl font-light tracking-tight text-ink">{title}</h1>
          ) : (
            title
          )}
          {meta}
        </div>
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}
