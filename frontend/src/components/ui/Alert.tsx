import React, { type ReactNode } from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, type LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Tone } from "./Badge";

type AlertTone = Exclude<Tone, "neutral">;

const TONE_CLASSES: Record<AlertTone, string> = {
  danger: "bg-danger-soft border-danger-line text-danger-ink",
  warning: "bg-warning-soft border-warning-line text-warning-ink",
  success: "bg-success-soft border-success-line text-success-ink",
  info: "bg-info-soft border-info-line text-info-ink",
};

const ICONS: Record<AlertTone, LucideIcon> = {
  danger: AlertCircle,
  warning: AlertTriangle,
  success: CheckCircle2,
  info: Info,
};

interface AlertProps {
  tone?: AlertTone;
  action?: ReactNode;
  className?: string;
  children: ReactNode;
}

/**
 * Inline message box with an icon and an optional action on the right.
 *
 * Danger alerts use ``role="alert"`` so screen readers announce failures at once; the other
 * tones use ``role="status"``.
 *
 * @param props - Tone, message, and an optional action such as a retry button.
 * @returns The alert box.
 */
export function Alert({ tone = "danger", action, className, children }: AlertProps) {
  const Icon = ICONS[tone];
  return (
    <div
      role={tone === "danger" ? "alert" : "status"}
      className={cn(
        "flex items-center justify-between gap-3 rounded-xl border px-3.5 py-3 text-sm",
        TONE_CLASSES[tone],
        className
      )}
    >
      <div className="flex min-w-0 items-start gap-2.5">
        <Icon aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
        <div className="min-w-0 break-words">{children}</div>
      </div>
      {action}
    </div>
  );
}
