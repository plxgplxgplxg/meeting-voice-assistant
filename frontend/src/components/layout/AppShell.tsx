"use client";

import React, { useEffect } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Loader2 } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { allowsGuestAccess, buildLoginUrl } from "@/lib/auth-redirect";
import { AppHeader } from "./AppHeader";

function FullPageSpinner() {
  return (
    <div className="flex-1 flex items-center justify-center py-24">
      <Loader2 className="w-6 h-6 animate-spin text-emerald-600" />
    </div>
  );
}

/**
 * Frame and route guard for every page that needs an account.
 *
 * Signed-out visitors are sent to the login page with the page they asked for in
 * `next`; the protected page is not rendered meanwhile, so it fires no API calls that
 * would only fail. A meeting opened through a share link is the one exception.
 *
 * @param props - The page to protect.
 * @returns The header with the page, a spinner, or nothing while redirecting.
 */
export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const search = useSearchParams().toString();

  const mustSignIn = !isLoading && !user && !allowsGuestAccess(pathname, search);

  useEffect(() => {
    if (mustSignIn) router.replace(buildLoginUrl(search ? `${pathname}?${search}` : pathname));
  }, [mustSignIn, router, pathname, search]);

  return (
    <>
      <AppHeader />
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-8">
        {isLoading || mustSignIn ? <FullPageSpinner /> : children}
      </main>
    </>
  );
}
