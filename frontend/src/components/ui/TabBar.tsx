"use client";

import React from "react";
import type { Segment } from "@/components/ui/SegmentedControl";
import { cn } from "@/lib/utils";

interface TabBarProps<K extends string> {
  items: readonly Segment<K>[];
  value: K;
  onChange: (key: K) => void;
  /** Accessible name of the tab list. */
  label: string;
  className?: string;
}

/**
 * Tab strip with an underline under the active tab, for panels that swap their body.
 *
 * @param props - Items, the selected key, the change handler and an accessible label.
 * @returns The ARIA tablist.
 */
export function TabBar<K extends string>({ items, value, onChange, label, className }: TabBarProps<K>) {
  return (
    <div role="tablist" aria-label={label} className={cn("flex min-w-0 items-center gap-3 overflow-x-auto", className)}>
      {items.map(({ key, label: text, icon: Icon }) => {
        const active = key === value;
        return (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(key)}
            className={cn(
              "relative flex h-11 shrink-0 items-center gap-1.5 whitespace-nowrap text-[13px] font-semibold transition-colors sm:text-[14px]",
              active ? "text-brand" : "text-ink-muted hover:text-ink"
            )}
          >
            {Icon && <Icon aria-hidden="true" className="h-4 w-4" />}
            <span>{text}</span>
            {active && <span aria-hidden="true" className="absolute -bottom-px left-0 h-0.5 w-full rounded-full bg-brand" />}
          </button>
        );
      })}
    </div>
  );
}
