"use client";

import React from "react";
import { PANEL_MAX_WIDTH, PANEL_MIN_WIDTH } from "@/hooks/useAssistantPanelLayout";

const KEY_STEP_PX = 24;

interface PanelResizerProps {
  width: number;
  onWidthChange: (width: number) => void;
}

/**
 * Vertical handle that resizes the assistant panel by dragging or with the arrow keys.
 *
 * The panel sits on the right, so dragging left makes it wider. Home and End jump to the limits.
 *
 * @param props - Current panel width in px and the change handler.
 * @returns A focusable ARIA separator, visible from the ``lg`` breakpoint up.
 */
export function PanelResizer({ width, onWidthChange }: PanelResizerProps) {
  const startDrag = (event: React.PointerEvent<HTMLDivElement>): void => {
    event.preventDefault();
    const startX = event.clientX;
    const startWidth = width;
    const onMove = (move: PointerEvent): void => onWidthChange(startWidth + (startX - move.clientX));
    const onUp = (): void => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  };

  const handleKey = (event: React.KeyboardEvent<HTMLDivElement>): void => {
    const next: Record<string, number> = {
      ArrowLeft: width + KEY_STEP_PX,
      ArrowRight: width - KEY_STEP_PX,
      Home: PANEL_MAX_WIDTH,
      End: PANEL_MIN_WIDTH,
    };
    if (event.key in next) {
      event.preventDefault();
      onWidthChange(next[event.key]);
    }
  };

  return (
    <div
      role="separator"
      aria-orientation="vertical"
      aria-label="Đổi chiều rộng bảng trợ lý"
      aria-valuemin={PANEL_MIN_WIDTH}
      aria-valuemax={PANEL_MAX_WIDTH}
      aria-valuenow={width}
      tabIndex={0}
      onPointerDown={startDrag}
      onKeyDown={handleKey}
      className="hidden w-2 shrink-0 cursor-col-resize touch-none self-stretch rounded-full bg-line transition-colors hover:bg-line-strong focus-visible:bg-line-strong lg:block"
    />
  );
}
