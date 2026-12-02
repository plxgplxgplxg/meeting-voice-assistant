"use client";

import React from "react";
import Link from "next/link";
import { LogIn, LogOut, User } from "lucide-react";
import { QuotaBadge } from "@/components/billing/QuotaBadge";
import { Button, buttonStyles } from "@/components/ui/Button";
import { useAuth } from "@/lib/auth-context";
import { BrandLink } from "./BrandLink";
import { NavLinks } from "./NavLinks";

interface TopBarProps {
  /** Whether the sidebar is shown; without it the brand and nav live here. */
  hasSidebar: boolean;
}

/**
 * Slim bar above the page: quota, account link and sign-out.
 *
 * Below the ``md`` breakpoint (no sidebar) it also carries the brand and the nav row. Guests
 * who opened a share link see a login link instead of the account controls.
 *
 * @param props - Whether a sidebar is rendered next to it.
 * @returns The sticky bar.
 */
export function TopBar({ hasSidebar }: TopBarProps) {
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-canvas">
      <div className="flex min-h-14 flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2 sm:px-6">
        <div className={hasSidebar ? "md:hidden" : undefined}>
          <BrandLink compactOnMobile />
        </div>

        <div className="ml-auto flex items-center gap-2">
          <QuotaBadge />
          {user ? (
            <>
              <Link
                href="/settings/profile"
                title="Cài đặt tài khoản"
                className={buttonStyles({ variant: "secondary", size: "md" })}
              >
                <User aria-hidden="true" className="h-4 w-4" />
                <span className="hidden max-w-[160px] truncate sm:inline">
                  {user.full_name || user.email}
                </span>
              </Link>
              <Button variant="ghost" onClick={logout} aria-label="Đăng xuất" title="Đăng xuất">
                <LogOut aria-hidden="true" className="h-4 w-4" />
                <span className="hidden sm:inline">Đăng xuất</span>
              </Button>
            </>
          ) : (
            <Link href="/login" className={buttonStyles({ variant: "primary" })}>
              <LogIn aria-hidden="true" className="h-4 w-4" />
              <span>Đăng nhập</span>
            </Link>
          )}
        </div>

        {user && hasSidebar && (
          <div className="order-last w-full md:hidden">
            <NavLinks orientation="horizontal" />
          </div>
        )}
      </div>
    </header>
  );
}
