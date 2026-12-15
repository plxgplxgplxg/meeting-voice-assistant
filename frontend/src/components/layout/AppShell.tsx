"use client";

import React, { useEffect } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { BottomTabBar } from "./BottomTabBar";
import { VerifyEmailBanner } from "@/components/auth/VerifyEmailBanner";
import { PageSpinner } from "@/components/ui/Spinner";
import { useAuth } from "@/lib/auth-context";
import { allowsGuestAccess, buildLoginUrl } from "@/lib/auth-redirect";
import { useSidebarCollapsed } from "@/hooks/useSidebarCollapsed";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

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
  const [collapsed, toggleSidebar] = useSidebarCollapsed();
  const hasSidebar = user !== null || isLoading;

  useEffect(() => {
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) {
      void navigator.serviceWorker.register("/sw.js").catch((error: unknown) => {
        console.warn("Service worker registration failed", error);
      });
    }
  }, []);

  const mustSignIn = !isLoading && !user && !allowsGuestAccess(pathname, search);

  useEffect(() => {
    if (mustSignIn) router.replace(buildLoginUrl(search ? `${pathname}?${search}` : pathname));
  }, [mustSignIn, router, pathname, search]);

  return (
    <div className="flex min-h-screen">
      {hasSidebar && <Sidebar collapsed={collapsed} onToggle={toggleSidebar} />}
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar hasSidebar={hasSidebar} />
        <VerifyEmailBanner />
        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 pb-24 pt-6 sm:px-6 sm:pb-8">
          {isLoading || mustSignIn ? <PageSpinner className="py-24" /> : children}
        </main>
      </div>
      {user && <BottomTabBar />}
    </div>
  );
}
