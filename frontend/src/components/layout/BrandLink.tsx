import React from "react";
import Link from "next/link";
import { Mic } from "lucide-react";

/**
 * Product logo that links to the dashboard.
 *
 * @param props - ``compactOnMobile`` shows only the logo mark below the ``sm`` breakpoint.
 * @returns The brand link.
 */
export function BrandLink({ compactOnMobile = false }: { compactOnMobile?: boolean }) {
  const wordmarkVisibility = compactOnMobile ? "hidden sm:flex" : "flex";
  return (
    <Link href="/" aria-label="VoiceAssistant" className="flex items-center gap-2.5">
      <div className="w-8 h-8 rounded-xl bg-slate-900 text-white flex items-center justify-center shadow-xs">
        <Mic className="w-4 h-4 text-emerald-400" />
      </div>
      <div className={`${wordmarkVisibility} items-center gap-2`}>
        <span className="font-extrabold text-base tracking-tight text-slate-900">
          VoiceAssistant
        </span>
        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200 uppercase tracking-wider">
          PRO
        </span>
      </div>
    </Link>
  );
}
