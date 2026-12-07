import React from "react";
import { cn } from "@/lib/utils";

interface ProgressBarProps {
  /** Completion from 0 to 100. */
  percent: number;
  /** Accessible name, for example "Tiến độ phiên âm". */
  label: string;
  className?: string;
}

/**
 * Horizontal progress bar with a smooth fill.
 *
 * The width changes with a linear transition slightly longer than the interval between updates, so
 * the bar glides instead of jumping when a new estimate arrives.
 *
 * @param props - Percentage and accessible label.
 * @returns A ``progressbar`` element.
 */
export function ProgressBar({ percent, label, className }: ProgressBarProps) {
  const value = Math.min(100, Math.max(0, Math.round(percent)));
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={value}
      className={cn("h-1.5 w-full overflow-hidden rounded-full bg-black/10", className)}
    >
      <div
        className="h-full rounded-full bg-brand transition-[width] duration-[1200ms] ease-linear motion-reduce:transition-none"
        style={{ width: `${value}%` }}
      />
    </div>
  );
}
