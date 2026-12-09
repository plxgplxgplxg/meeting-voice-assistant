"use client";

import { useCallback, useEffect, useState } from "react";
import { useResizableSize } from "@/hooks/useResizableSize";

const OPEN_KEY = "assistant_panel_open";
const WIDTH_KEY = "assistant_panel_width";

export const PANEL_MIN_WIDTH = 360;
export const PANEL_MAX_WIDTH = 760;
export const PANEL_DEFAULT_WIDTH = 480;

interface AssistantPanelLayout {
  isOpen: boolean;
  width: number;
  limits: { min: number; max: number };
  toggle: () => void;
  setWidth: (width: number) => void;
  resetWidth: () => void;
}

/**
 * Open state and width of the assistant side panel, remembered across visits.
 *
 * Stored values are read after mount so server and first client render agree.
 *
 * @param maxWidth - Largest width the container allows right now, in px (never above the hard cap).
 * @returns Whether the panel is open, its width and limits in px, a toggle, a width setter and a reset.
 */
export function useAssistantPanelLayout(maxWidth: number = PANEL_MAX_WIDTH): AssistantPanelLayout {
  const [isOpen, setIsOpen] = useState(true);
  const limits = { min: PANEL_MIN_WIDTH, max: Math.min(PANEL_MAX_WIDTH, maxWidth) };
  const { size, setSize, reset } = useResizableSize({
    storageKey: WIDTH_KEY,
    defaultSize: PANEL_DEFAULT_WIDTH,
    limits,
  });

  useEffect(() => {
    // Hydrating from localStorage after mount keeps server and client markup identical.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setIsOpen(localStorage.getItem(OPEN_KEY) !== "0");
  }, []);

  const toggle = useCallback(() => {
    setIsOpen((current) => {
      localStorage.setItem(OPEN_KEY, current ? "0" : "1");
      return !current;
    });
  }, []);

  return { isOpen, width: size, limits, toggle, setWidth: setSize, resetWidth: reset };
}
