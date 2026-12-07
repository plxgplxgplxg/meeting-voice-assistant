import React from "react";
import { cn } from "@/lib/utils";

interface SectionHeadingProps {
  eyebrow: string;
  title: string;
  description?: string;
  /** Use light text on a dark section. */
  inverted?: boolean;
  /** Heading element; the page title uses ``h1``. */
  as?: "h1" | "h2";
  className?: string;
}

/**
 * Centered heading of a landing section: small eyebrow, large light title, optional lead.
 *
 * @param props - Texts and whether the section background is dark.
 * @returns The heading block.
 */
export function SectionHeading({
  eyebrow,
  title,
  description,
  inverted = false,
  as: Heading = "h2",
  className,
}: SectionHeadingProps) {
  return (
    <div className={cn("mx-auto max-w-2xl text-center", className)}>
      <p
        className={cn(
          "text-[11px] font-medium uppercase tracking-[0.14em] sm:text-xs",
          inverted ? "text-white/60" : "text-ink-muted"
        )}
      >
        {eyebrow}
      </p>
      <Heading
        className={cn(
          "mt-3 text-balance text-[24px] font-normal leading-[1.2] tracking-tight sm:text-4xl sm:font-light lg:text-[44px]",
          inverted ? "text-white" : "text-ink"
        )}
      >
        {title}
      </Heading>
      {description && (
        <p className={cn("mt-3 text-[14px] sm:text-base", inverted ? "text-white/65" : "text-ink-muted")}>
          {description}
        </p>
      )}
    </div>
  );
}
