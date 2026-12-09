"use client";

import React, { useEffect, useRef, useState } from "react";
import { nextSizeFromKey, type ResizeOrientation, type SizeLimits } from "@/lib/panel-size";
import { cn } from "@/lib/utils";

const DEFAULT_KEY_STEP_PX = 24;

interface DragStart {
  pointer: number;
  size: number;
}

interface ResizeHandleProps {
  /** ``vertical`` is a vertical line that changes a width; ``horizontal`` changes a height. */
  orientation: ResizeOrientation;
  /** Current size of the panel the handle resizes, in px. */
  value: number;
  limits: SizeLimits;
  onChange: (size: number) => void;
  /** Called on double click, to restore the default size. */
  onReset?: () => void;
  /** Accessible name, e.g. "Đổi chiều rộng bảng bên phải". */
  label: string;
  /**
   * True when the resized panel lies right of or below the handle, so dragging toward its far edge
   * makes it smaller (the usual case for a side panel and a bottom player).
   */
  invert?: boolean;
  step?: number;
  className?: string;
}

/**
 * Splitter between two panels, resized by dragging, touch or the keyboard like a table column.
 *
 * It shows a small grip at rest and a full line in the brand colour on hover, focus and drag. The
 * pointer is captured while dragging, so the cursor and the drag survive leaving the handle. Arrow
 * keys move the boundary (Shift for bigger steps), Home and End jump to the limits and a double
 * click resets the size.
 *
 * @param props - Orientation, current size, limits, change handler and accessibility label.
 * @returns A focusable ARIA separator; hide or show it with ``className``.
 */
export function ResizeHandle({
  orientation,
  value,
  limits,
  onChange,
  onReset,
  label,
  invert = true,
  step = DEFAULT_KEY_STEP_PX,
  className,
}: ResizeHandleProps) {
  const dragStart = useRef<DragStart | null>(null);
  const [dragging, setDragging] = useState(false);
  const isVertical = orientation === "vertical";

  useEffect(() => {
    if (!dragging) return;
    const { body } = document;
    const previous = { cursor: body.style.cursor, userSelect: body.style.userSelect };
    body.style.cursor = isVertical ? "col-resize" : "row-resize";
    body.style.userSelect = "none";
    return () => {
      body.style.cursor = previous.cursor;
      body.style.userSelect = previous.userSelect;
    };
  }, [dragging, isVertical]);

  const pointerPosition = (event: React.PointerEvent<HTMLDivElement>): number =>
    isVertical ? event.clientX : event.clientY;

  const handlePointerDown = (event: React.PointerEvent<HTMLDivElement>): void => {
    if (event.button !== 0) return;
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    dragStart.current = { pointer: pointerPosition(event), size: value };
    setDragging(true);
  };

  const handlePointerMove = (event: React.PointerEvent<HTMLDivElement>): void => {
    const start = dragStart.current;
    if (!start) return;
    const delta = pointerPosition(event) - start.pointer;
    onChange(start.size + (invert ? -delta : delta));
  };

  const endDrag = (): void => {
    dragStart.current = null;
    setDragging(false);
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLDivElement>): void => {
    const next = nextSizeFromKey({
      key: event.key,
      shiftKey: event.shiftKey,
      size: value,
      limits,
      step,
      orientation,
      invert,
    });
    if (next === null) return;
    event.preventDefault();
    onChange(next);
  };

  return (
    <div
      role="separator"
      aria-orientation={orientation}
      aria-label={label}
      aria-valuemin={limits.min}
      aria-valuemax={Math.max(limits.min, limits.max)}
      aria-valuenow={value}
      tabIndex={0}
      title="Kéo để đổi kích thước, nhấp đúp để đặt lại"
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={endDrag}
      onPointerCancel={endDrag}
      onLostPointerCapture={endDrag}
      onKeyDown={handleKeyDown}
      onDoubleClick={onReset}
      className={cn(
        "group flex shrink-0 touch-none select-none items-center justify-center outline-none",
        isVertical ? "w-5 cursor-col-resize self-stretch" : "h-5 w-full cursor-row-resize",
        className
      )}
    >
      <span
        aria-hidden="true"
        className={cn(
          "rounded-full transition-all duration-150",
          dragging
            ? "bg-brand"
            : "bg-line-strong group-hover:bg-brand group-focus-visible:bg-brand",
          isVertical
            ? cn("w-1 group-hover:w-0.5 group-focus-visible:w-0.5", dragging ? "h-full w-0.5" : "h-10 group-hover:h-full group-focus-visible:h-full")
            : cn("h-1 group-hover:h-0.5 group-focus-visible:h-0.5", dragging ? "h-0.5 w-full" : "w-10 group-hover:w-full group-focus-visible:w-full")
        )}
      />
    </div>
  );
}
