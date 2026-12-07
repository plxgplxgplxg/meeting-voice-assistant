import React from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { BrandLink } from "@/components/layout/BrandLink";

/**
 * Top row of the form column: brand on small screens, links back to the landing page and pricing.
 *
 * @returns The bar.
 */
export function AuthTopBar() {
  return (
    <div className="flex h-14 items-center justify-between px-4 sm:h-16 sm:px-8">
      <div className="lg:invisible">
        <BrandLink />
      </div>
      <nav aria-label="Liên kết nhanh" className="flex items-center gap-1 text-[13px] sm:text-sm">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-ink-soft transition-colors hover:bg-black/5 hover:text-ink"
        >
          <ArrowLeft aria-hidden="true" className="h-3.5 w-3.5" />
          Trang chủ
        </Link>
        <Link
          href="/pricing"
          className="rounded-full px-3 py-1.5 text-ink-soft transition-colors hover:bg-black/5 hover:text-ink"
        >
          Bảng giá
        </Link>
      </nav>
    </div>
  );
}
