import React, { Suspense } from "react";
import { AuthRedirect } from "@/components/auth/AuthRedirect";
import { AuthSidePanel } from "@/components/auth/AuthSidePanel";
import { AuthTopBar } from "@/components/auth/AuthTopBar";

/**
 * Frame of the login and register pages: brand panel on the left, form column on the right.
 *
 * @param props - The page to frame.
 * @returns The two-column auth shell.
 */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[5fr_6fr]">
      <AuthSidePanel />
      <div className="flex min-h-screen flex-col bg-canvas lg:min-h-0">
        <Suspense fallback={null}>
          <AuthRedirect />
        </Suspense>
        <AuthTopBar />
        <main className="flex flex-1 items-center justify-center px-4 py-8 sm:px-8">
          <div className="w-full max-w-sm">
            <Suspense fallback={null}>{children}</Suspense>
          </div>
        </main>
      </div>
    </div>
  );
}
