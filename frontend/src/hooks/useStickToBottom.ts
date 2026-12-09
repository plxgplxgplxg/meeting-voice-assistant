import { useCallback, useEffect, useRef } from "react";
import type { RefObject, UIEventHandler } from "react";
import { isNearBottom } from "@/lib/scroll";

/**
 * Keeps a scrollable list pinned to its end while content grows, unless the reader scrolled up.
 *
 * @param watch - Values whose change means new content arrived (message count, streamed text,
 *   pending proposals).
 * @returns The ref and scroll handler for the scroll container, and a function that scrolls to the
 *   end and pins the list again (call it when the user sends a message).
 */
export function useStickToBottom<T extends HTMLElement>(
  watch: readonly unknown[]
): {
  ref: RefObject<T | null>;
  onScroll: UIEventHandler<T>;
  pin: () => void;
} {
  const ref = useRef<T | null>(null);
  const pinned = useRef(true);

  const onScroll: UIEventHandler<T> = useCallback((event) => {
    pinned.current = isNearBottom(event.currentTarget);
  }, []);

  const pin = useCallback(() => {
    pinned.current = true;
    const el = ref.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, []);

  useEffect(() => {
    const el = ref.current;
    if (el && pinned.current) el.scrollTop = el.scrollHeight;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, watch);

  return { ref, onScroll, pin };
}
