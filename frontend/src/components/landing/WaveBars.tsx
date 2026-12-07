import React from "react";
import { cn } from "@/lib/utils";

interface WaveBarsProps {
  /** Number of vertical bars. */
  count: number;
  /** Bars up to this fraction (0-1) use the active colour, as a played portion of audio. */
  progress?: number;
  /** Tailwind classes of the bar height container, for example ``h-8``. */
  className?: string;
  /** Tailwind class of the active bar colour. */
  activeClassName?: string;
  /** Tailwind class of the idle bar colour. */
  idleClassName?: string;
  /** Pulse the bars; motion is skipped when the visitor prefers reduced motion. */
  animated?: boolean;
}

function barHeight(index: number): number {
  const shape = Math.abs(Math.sin(index * 0.62) * Math.cos(index * 0.21));
  return Math.round(24 + shape * 76);
}

/**
 * Decorative audio waveform drawn with CSS only.
 *
 * Heights come from a fixed formula so server and client render the same bars.
 *
 * @param props - Bar count, played fraction, colours and animation switch.
 * @returns A hidden-from-assistive-tech row of bars.
 */
export function WaveBars({
  count,
  progress = 1,
  className = "h-8",
  activeClassName = "bg-ink",
  idleClassName = "bg-black/15",
  animated = false,
}: WaveBarsProps) {
  return (
    <span aria-hidden="true" className={cn("flex items-center justify-between gap-[2px]", className)}>
      {Array.from({ length: count }, (_, index) => (
        <i
          key={index}
          className={cn(
            "block w-[2px] flex-1 origin-center rounded-full sm:w-[3px]",
            index / count < progress ? activeClassName : idleClassName,
            animated && "motion-safe:animate-wave"
          )}
          style={{
            height: `${barHeight(index)}%`,
            animationDelay: animated ? `${(index % 11) * 0.09}s` : undefined,
          }}
        />
      ))}
    </span>
  );
}
