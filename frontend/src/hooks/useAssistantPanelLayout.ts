"use client";

import { useCallback, useEffect, useState } from "react";

const OPEN_KEY = "assistant_panel_open";
const WIDTH_KEY = "assistant_panel_width";

export const PANEL_MIN_WIDTH = 360;
export const PANEL_MAX_WIDTH = 760;
export const PANEL_DEFAULT_WIDTH = 480;

interface AssistantPanelLayout {
  isOpen: boolean;
  width: number;
  toggle: () => void;
  setWidth: (width: number) => void;
}

function clampWidth(width: number): number {
  return Math.min(PANEL_MAX_WIDTH, Math.max(PANEL_MIN_WIDTH, Math.round(width)));
}

/**
 * Open state and width of the assistant side panel, remembered across visits.
 *
 * Stored values are read after mount so server and first client render agree.
 *
 * @returns Whether the panel is open, its width in px, a toggle and a width setter.
 */
export function useAssistantPanelLayout(): AssistantPanelLayout {
  const [isOpen, setIsOpen] = useState(true);
  const [width, setWidthState] = useState(PANEL_DEFAULT_WIDTH);

  useEffect(() => {
    // Hydrating from localStorage after mount keeps server and client markup identical.
    /* eslint-disable react-hooks/set-state-in-effect */
    setIsOpen(localStorage.getItem(OPEN_KEY) !== "0");
    const stored = Number(localStorage.getItem(WIDTH_KEY));
    if (Number.isFinite(stored) && stored > 0) setWidthState(clampWidth(stored));
    /* eslint-enable react-hooks/set-state-in-effect */
  }, []);

  const toggle = useCallback(() => {
    setIsOpen((current) => {
      localStorage.setItem(OPEN_KEY, current ? "0" : "1");
      return !current;
    });
  }, []);

  const setWidth = useCallback((next: number) => {
    const clamped = clampWidth(next);
    localStorage.setItem(WIDTH_KEY, String(clamped));
    setWidthState(clamped);
  }, []);

  return { isOpen, width, toggle, setWidth };
}
