"use client";

import { useEffect, useRef, type RefObject } from "react";

/**
 * Dismiss a popover when Escape is pressed or the pointer goes down outside it.
 *
 * @param containerRef - Element that counts as "inside" (trigger and popover).
 * @param isOpen - Whether the popover is open; no listeners are attached while closed.
 * @param onDismiss - Called when the popover should close.
 */
export function useDismiss(
  containerRef: RefObject<HTMLElement | null>,
  isOpen: boolean,
  onDismiss: () => void
): void {
  const onDismissRef = useRef(onDismiss);

  useEffect(() => {
    onDismissRef.current = onDismiss;
  }, [onDismiss]);

  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (event: KeyboardEvent): void => {
      if (event.key === "Escape") onDismissRef.current();
    };
    const handlePointerDown = (event: PointerEvent): void => {
      const container = containerRef.current;
      if (container && event.target instanceof Node && !container.contains(event.target)) {
        onDismissRef.current();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("pointerdown", handlePointerDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("pointerdown", handlePointerDown);
    };
  }, [containerRef, isOpen]);
}
