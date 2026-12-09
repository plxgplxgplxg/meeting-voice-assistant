"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import { computeFillHeight } from "@/lib/panel-size";

interface FillHeightOptions {
  bottomMargin: number;
  minHeight: number;
}

/**
 * Height that makes an element end at the bottom of the viewport.
 *
 * The distance from the top of the document is used, so the value does not change while the page
 * scrolls; it is measured again when the window or the content above the element changes size.
 *
 * @param options - Space to keep below the element and the smallest height to return, in px.
 * @returns A ref for the element and the height in px, ``null`` until measured.
 */
export function useViewportFillHeight<T extends HTMLElement>({
  bottomMargin,
  minHeight,
}: FillHeightOptions): { ref: RefObject<T | null>; height: number | null } {
  const ref = useRef<T | null>(null);
  const [height, setHeight] = useState<number | null>(null);

  useEffect(() => {
    const measure = (): void => {
      const element = ref.current;
      if (!element) return;
      const top = element.getBoundingClientRect().top + window.scrollY;
      setHeight(computeFillHeight(window.innerHeight, top, bottomMargin, minHeight));
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(document.body);
    window.addEventListener("resize", measure);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", measure);
    };
  }, [bottomMargin, minHeight]);

  return { ref, height };
}
