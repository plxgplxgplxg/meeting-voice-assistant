"use client";

import { useEffect, useRef, useState, type RefObject } from "react";

export interface ElementSize {
  width: number;
  height: number;
}

/**
 * Tracks the content box of an element with a ResizeObserver.
 *
 * @returns A ref for the element and its last measured size, ``0 x 0`` until measured.
 */
export function useElementSize<T extends HTMLElement>(): { ref: RefObject<T | null>; size: ElementSize } {
  const ref = useRef<T | null>(null);
  const [size, setSize] = useState<ElementSize>({ width: 0, height: 0 });

  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      setSize((previous) =>
        previous.width === Math.round(width) && previous.height === Math.round(height)
          ? previous
          : { width: Math.round(width), height: Math.round(height) }
      );
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return { ref, size };
}
