"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { clampSize, readStoredSize, writeStoredSize, type SizeLimits } from "@/lib/panel-size";

interface ResizableSizeOptions {
  storageKey: string;
  defaultSize: number;
  limits: SizeLimits;
}

export interface ResizableSize {
  /** Size in px, always inside the current limits. */
  size: number;
  setSize: (next: number) => void;
  reset: () => void;
}

function browserStorage(): Storage | null {
  return typeof window === "undefined" ? null : window.localStorage;
}

/**
 * A panel size in px that the user can change and that is remembered across visits.
 *
 * The stored value is read after mount so server and first client render agree. The limits may
 * change with the container (a narrow window lowers the maximum); the remembered value is kept and
 * only the displayed one is clamped, so widening the window brings the choice back.
 *
 * @param options - Storage key, default size and the current minimum and maximum in px.
 * @returns The effective size, a setter that clamps and stores, and a reset to the default.
 */
export function useResizableSize({ storageKey, defaultSize, limits }: ResizableSizeOptions): ResizableSize {
  const { min, max } = limits;
  const [preferred, setPreferred] = useState(defaultSize);

  useEffect(() => {
    const stored = readStoredSize(browserStorage(), storageKey, { min, max: Number.MAX_SAFE_INTEGER });
    // Hydrating from localStorage after mount keeps server and client markup identical.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (stored !== null) setPreferred(stored);
  }, [storageKey, min]);

  const size = useMemo(() => clampSize(preferred, { min, max }), [preferred, min, max]);

  const setSize = useCallback(
    (next: number): void => {
      const clamped = clampSize(next, { min, max });
      writeStoredSize(browserStorage(), storageKey, clamped);
      setPreferred(clamped);
    },
    [storageKey, min, max]
  );

  const reset = useCallback((): void => {
    writeStoredSize(browserStorage(), storageKey, defaultSize);
    setPreferred(defaultSize);
  }, [storageKey, defaultSize]);

  return { size, setSize, reset };
}
