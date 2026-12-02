"use client";

import React from "react";
import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

export interface Segment<K extends string> {
  key: K;
  label: string;
  icon?: LucideIcon;
}

interface SegmentedControlProps<K extends string> {
  items: readonly Segment<K>[];
  value: K;
  onChange: (key: K) => void;
  /** ``tabs`` swaps panels (ARIA tablist); ``toggle`` filters or picks a value (pressed buttons). */
  semantics: "tabs" | "toggle";
  size?: "sm" | "md";
  fullWidth?: boolean;
  className?: string;
}

/**
 * Pill-shaped switcher: a gray track with a white raised thumb on the active item.
 *
 * @param props - Items, current value, change handler and the ARIA semantics to use.
 * @returns The control.
 */
export function SegmentedControl<K extends string>({
  items,
  value,
  onChange,
  semantics,
  size = "md",
  fullWidth = false,
  className,
}: SegmentedControlProps<K>) {
  const isTabs = semantics === "tabs";
  return (
    <div
      role={isTabs ? "tablist" : "group"}
      className={cn("inline-flex items-center gap-0.5 rounded-full bg-surface p-1", fullWidth && "flex w-full", className)}
    >
      {items.map(({ key, label, icon: Icon }) => {
        const active = key === value;
        return (
          <button
            key={key}
            type="button"
            role={isTabs ? "tab" : undefined}
            aria-selected={isTabs ? active : undefined}
            aria-pressed={isTabs ? undefined : active}
            onClick={() => onChange(key)}
            className={cn(
              "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-full font-medium transition-[background-color,color,box-shadow] duration-150",
              size === "sm" ? "h-7 px-2.5 text-xs" : "h-8 px-3.5 text-[13px]",
              fullWidth && "min-w-0 flex-auto px-2",
              active ? "bg-white text-ink shadow-hairline" : "text-ink-muted hover:text-ink"
            )}
          >
            {Icon && <Icon aria-hidden="true" className="h-3.5 w-3.5" />}
            <span className="truncate">{label}</span>
          </button>
        );
      })}
    </div>
  );
}
