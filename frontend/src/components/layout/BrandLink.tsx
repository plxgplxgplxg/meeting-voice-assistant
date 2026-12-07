"use client";

import React from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";
import { HOME_PATH } from "@/lib/auth-redirect";
import { cn } from "@/lib/utils";

/** Two vertical bars, the product mark. */
function BrandMark() {
  return (
    <span aria-hidden="true" className="flex h-5 items-center gap-[3px]">
      <i className="h-full w-[3px] rounded-full bg-ink" />
      <i className="h-full w-[3px] rounded-full bg-ink" />
    </span>
  );
}

interface BrandLinkProps {
  /** Show only the mark (collapsed sidebar). */
  iconOnly?: boolean;
  /** Show only the mark below the ``sm`` breakpoint. */
  compactOnMobile?: boolean;
}

/**
 * Product logo; it opens the meeting list for a signed-in user and the landing page otherwise.
 *
 * @param props - ``iconOnly`` or ``compactOnMobile`` hide the wordmark.
 * @returns The brand link.
 */
export function BrandLink({ iconOnly = false, compactOnMobile = false }: BrandLinkProps) {
  const { user } = useAuth();

  return (
    <Link href={user ? HOME_PATH : "/"} aria-label="VoiceAssistant" className="flex items-center gap-2">
      <BrandMark />
      {!iconOnly && (
        <span
          className={cn(
            "items-center text-[17px] font-semibold tracking-tight text-ink",
            compactOnMobile ? "hidden sm:flex" : "flex"
          )}
        >
          VoiceAssistant
        </span>
      )}
    </Link>
  );
}
