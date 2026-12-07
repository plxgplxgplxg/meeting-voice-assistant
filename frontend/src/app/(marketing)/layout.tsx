import React from "react";
import { LandingFooter } from "@/components/landing/LandingFooter";
import { LandingHeader } from "@/components/landing/LandingHeader";

/**
 * Frame of the public marketing pages: sticky header, content and footer.
 *
 * Body text is 14px on phones and grows from the ``sm`` breakpoint, matching the compact
 * type of other transcript products.
 *
 * @param props - The page to frame.
 * @returns The marketing shell.
 */
export default function MarketingLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col overflow-x-clip text-[14px] leading-relaxed sm:text-base">
      <LandingHeader />
      <main className="flex-1">{children}</main>
      <LandingFooter />
    </div>
  );
}
