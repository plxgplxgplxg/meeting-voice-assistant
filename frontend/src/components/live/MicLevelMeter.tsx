"use client";

import React from "react";

interface MicLevelMeterProps {
  level: number;
  active: boolean;
}

const BARS = 24;

/**
 * Bar meter of the microphone level, so the user can see the microphone is picking up sound.
 *
 * @param props - Level between 0 and 1 and whether the recording is running (a paused meter stays flat).
 */
export function MicLevelMeter({ level, active }: MicLevelMeterProps): React.JSX.Element {
  const lit = active ? Math.min(BARS, Math.round(Math.sqrt(level) * BARS * 1.6)) : 0;
  return (
    <div className="flex h-8 items-end justify-center gap-1" role="img" aria-label="Mức âm thanh của microphone">
      {Array.from({ length: BARS }, (_, index) => (
        <span
          key={index}
          className={`w-1 rounded-full transition-all ${index < lit ? "bg-ink" : "bg-line"}`}
          style={{ height: `${30 + (index % 6) * 12}%` }}
        />
      ))}
    </div>
  );
}
