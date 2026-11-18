import React, { Suspense } from "react";
import { BrandLink } from "@/components/layout/BrandLink";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <header className="border-b border-slate-200 bg-white/95">
        <div className="max-w-7xl mx-auto px-4 h-16 flex items-center">
          <BrandLink />
        </div>
      </header>
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-8">
        <Suspense fallback={null}>{children}</Suspense>
      </main>
    </>
  );
}
