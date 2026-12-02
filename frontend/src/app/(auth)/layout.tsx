import React, { Suspense } from "react";
import { BrandLink } from "@/components/layout/BrandLink";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <header className="border-b border-line bg-canvas">
        <div className="mx-auto flex h-16 max-w-7xl items-center px-4 sm:px-6">
          <BrandLink />
        </div>
      </header>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-10 sm:px-6">
        <Suspense fallback={null}>{children}</Suspense>
      </main>
    </>
  );
}
