"use client";

import React, { type ReactNode } from "react";
import { cn } from "@/lib/utils";

interface OverlayProps {
  onDismiss: () => void;
  align?: "center" | "end";
  children: ReactNode;
}

/**
 * Full-screen scrim that dismisses on a click outside its content.
 *
 * Shared by {@link Modal} and {@link Sheet}. It uses a flat translucent fill instead of a
 * backdrop blur, which is expensive to repaint while the page behind keeps updating.
 *
 * @param props - Dismiss handler, content alignment and the dialog content.
 * @returns The scrim element.
 */
export function Overlay({ onDismiss, align = "center", children }: OverlayProps) {
  return (
    <div
      data-overlay
      className={cn(
        "fixed inset-0 z-50 flex animate-fade-in bg-black/40",
        align === "center" ? "items-center justify-center p-4" : "justify-end"
      )}
      onClick={(event) => {
        if (event.target === event.currentTarget) onDismiss();
      }}
    >
      {children}
    </div>
  );
}
