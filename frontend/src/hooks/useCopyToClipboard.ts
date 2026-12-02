"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const COPIED_RESET_MS = 2000;

interface CopyToClipboard<K extends string> {
  /** Key of the value copied most recently, until the confirmation expires. */
  copiedKey: K | null;
  /** True when the browser refused the last copy (permission or insecure context). */
  failed: boolean;
  copy: (key: K, text: string) => Promise<void>;
}

/**
 * Copy text to the clipboard and expose a short-lived confirmation per value.
 *
 * @returns The copied key, the failure flag and the ``copy`` action.
 */
export function useCopyToClipboard<K extends string>(): CopyToClipboard<K> {
  const [copiedKey, setCopiedKey] = useState<K | null>(null);
  const [failed, setFailed] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    []
  );

  const copy = useCallback(async (key: K, text: string): Promise<void> => {
    try {
      await navigator.clipboard.writeText(text);
      setFailed(false);
      setCopiedKey(key);
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopiedKey(null), COPIED_RESET_MS);
    } catch {
      setCopiedKey(null);
      setFailed(true);
    }
  }, []);

  return { copiedKey, failed, copy };
}
