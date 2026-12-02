import React, { type ButtonHTMLAttributes, type HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

/**
 * Floating menu surface positioned by its parent (which must be ``relative``).
 *
 * @param props - Native div props; pass ``left-0`` or ``right-0`` and a width via ``className``.
 * @returns The panel.
 */
export function PopoverPanel({ className, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "absolute z-30 mt-2 animate-pop-in rounded-2xl bg-white p-1.5 shadow-float",
        className
      )}
      {...rest}
    />
  );
}

interface MenuItemProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  selected?: boolean;
}

/**
 * Row of a {@link PopoverPanel}.
 *
 * @param props - Native button props; ``selected`` highlights the current choice.
 * @returns The menu row button.
 */
export function MenuItem({ selected = false, className, type = "button", ...rest }: MenuItemProps) {
  return (
    <button
      type={type}
      className={cn(
        "flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-sm transition-colors",
        "hover:bg-surface disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-transparent",
        selected ? "bg-surface font-medium text-ink" : "text-ink-soft",
        className
      )}
      {...rest}
    />
  );
}
