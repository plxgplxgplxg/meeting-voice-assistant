import React, { type ReactNode } from "react";
import { cn } from "@/lib/utils";

export type Tone = "neutral" | "success" | "warning" | "danger" | "info";

/** Background and text classes of a tone, for controls that must look like a badge. */
export const TONE_CLASSES: Record<Tone, string> = {
  neutral: "bg-surface text-ink-soft",
  success: "bg-success-soft text-success-ink",
  warning: "bg-warning-soft text-warning-ink",
  danger: "bg-danger-soft text-danger-ink",
  info: "bg-info-soft text-info-ink",
};

interface BadgeProps {
  tone?: Tone;
  pulse?: boolean;
  className?: string;
  children: ReactNode;
}

/**
 * Compact status label. It always carries text: icon-only dots use {@link StatusDot}.
 *
 * @param props - Tone, optional pulse for in-progress states, and the label.
 * @returns The badge element.
 */
export function Badge({ tone = "neutral", pulse = false, className, children }: BadgeProps) {
  return (
    <span
      data-badge
      className={cn(
        "inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium",
        TONE_CLASSES[tone],
        pulse && "animate-pulse",
        className
      )}
    >
      {children}
    </span>
  );
}

const DOT_CLASSES: Record<Tone, string> = {
  neutral: "bg-ink-faint",
  success: "bg-success",
  warning: "bg-warning",
  danger: "bg-danger",
  info: "bg-info",
};

/**
 * Small coloured dot, optionally with a ping ring for live activity.
 *
 * @param props - Tone and whether to animate it.
 * @returns A decorative dot (hidden from assistive technology).
 */
export function StatusDot({ tone = "warning", live = false }: { tone?: Tone; live?: boolean }) {
  return (
    <i aria-hidden="true" className="relative inline-flex h-2.5 w-2.5 shrink-0">
      {live && (
        <i className={cn("absolute inset-0 rounded-full opacity-60 animate-ping", DOT_CLASSES[tone])} />
      )}
      <i className={cn("relative h-2.5 w-2.5 rounded-full", DOT_CLASSES[tone])} />
    </i>
  );
}
