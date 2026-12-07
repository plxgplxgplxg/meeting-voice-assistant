"use client";

import { useCallback, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent, type RefObject } from "react";

/** Keys that move a scrollable list; pressing one means the reader is scrolling on purpose. */
const SCROLL_KEYS = new Set(["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " "]);

export interface FollowScroll {
  containerRef: RefObject<HTMLDivElement | null>;
  /** Whether the list should keep following playback or new lines. */
  follow: boolean;
  setFollow: (next: boolean) => void;
  /** Spread on the scroll container; turns follow off when the reader scrolls by hand. */
  userScrollProps: {
    onWheel: () => void;
    onTouchMove: () => void;
    onKeyDown: (event: KeyboardEvent<HTMLDivElement>) => void;
    onPointerDown: (event: PointerEvent<HTMLDivElement>) => void;
  };
  /**
   * Scroll the container so an element sits in a comfortable band, only when it is outside it.
   *
   * @param element - The element to bring into view.
   * @param behavior - ``auto`` jumps, ``smooth`` animates.
   */
  keepInView: (element: HTMLElement, behavior?: ScrollBehavior) => void;
  /** Scroll to the very end of the list. */
  scrollToEnd: (behavior?: ScrollBehavior) => void;
}

/**
 * Auto-follow behaviour of a scrolling list: follow by default, stop as soon as the reader scrolls.
 *
 * The container moves itself only through {@link FollowScroll.keepInView} and
 * {@link FollowScroll.scrollToEnd}, and the "reader took over" signal comes from wheel, touch,
 * keyboard and scrollbar events instead of ``scroll`` events, so our own scrolling can never be
 * mistaken for the reader's.
 *
 * @returns Refs, state and event handlers to attach to the scroll container.
 */
export function useFollowScroll(): FollowScroll {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [follow, setFollow] = useState(true);

  const stopFollowing = useCallback((): void => setFollow(false), []);

  const userScrollProps = useMemo<FollowScroll["userScrollProps"]>(
    () => ({
      onWheel: stopFollowing,
      onTouchMove: stopFollowing,
      onKeyDown: (event) => {
        const typing = event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement;
        if (SCROLL_KEYS.has(event.key) && !typing) stopFollowing();
      },
      // Only a press on the container itself is the scrollbar; presses on rows bubble up with another target.
      onPointerDown: (event) => {
        if (event.target === event.currentTarget) stopFollowing();
      },
    }),
    [stopFollowing]
  );

  const keepInView = useCallback((element: HTMLElement, behavior: ScrollBehavior = "smooth"): void => {
    const container = containerRef.current;
    if (!container) return;

    const box = container.getBoundingClientRect();
    const rect = element.getBoundingClientRect();
    const bandTop = box.top + box.height * 0.15;
    const bandBottom = box.top + box.height * 0.7;
    if (rect.top >= bandTop && rect.bottom <= bandBottom) return;

    const offset = rect.top - box.top + container.scrollTop;
    container.scrollTo({ top: Math.max(offset - box.height * 0.3, 0), behavior });
  }, []);

  const scrollToEnd = useCallback((behavior: ScrollBehavior = "auto"): void => {
    const container = containerRef.current;
    if (container) container.scrollTo({ top: container.scrollHeight, behavior });
  }, []);

  return { containerRef, follow, setFollow, userScrollProps, keepInView, scrollToEnd };
}
