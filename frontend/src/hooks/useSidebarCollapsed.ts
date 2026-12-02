"use client";

import { useCallback, useEffect, useState } from "react";

const STORAGE_KEY = "sidebar_collapsed";

/**
 * Collapsed state of the sidebar, remembered across visits.
 *
 * The stored value is read after mount so the server and first client render agree.
 *
 * @returns The collapsed flag and a toggle.
 */
export function useSidebarCollapsed(): [boolean, () => void] {
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    // Hydrating from localStorage after mount keeps server and client markup identical.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setCollapsed(localStorage.getItem(STORAGE_KEY) === "1");
  }, []);

  const toggle = useCallback(() => {
    setCollapsed((current) => {
      localStorage.setItem(STORAGE_KEY, current ? "0" : "1");
      return !current;
    });
  }, []);

  return [collapsed, toggle];
}
