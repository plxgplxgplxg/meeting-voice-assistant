"use client";

import { useCallback, useLayoutEffect, useRef } from "react";

/**
 * Wrap a callback in a function with a stable identity that always calls the latest version.
 *
 * Lets a parent pass a handler that closes over fresh state to a memoised child without
 * breaking the child's memoisation on every render.
 *
 * @param callback - The handler to call; may change on every render.
 * @returns A function whose identity never changes.
 */
export function useStableCallback<Args extends unknown[], Result>(
  callback: (...args: Args) => Result
): (...args: Args) => Result {
  const latest = useRef(callback);

  useLayoutEffect(() => {
    latest.current = callback;
  });

  return useCallback((...args: Args) => latest.current(...args), []);
}
