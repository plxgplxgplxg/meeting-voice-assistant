"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";
import { BrandLink } from "@/components/layout/BrandLink";
import { buttonStyles } from "@/components/ui/Button";
import { useAuth } from "@/lib/auth-context";
import { HOME_PATH } from "@/lib/auth-redirect";
import { cn } from "@/lib/utils";
import { LANDING_NAV_LINKS } from "./landing-content";

/**
 * Sticky top bar of the landing page: brand, section anchors and the sign-in actions.
 *
 * Below the ``lg`` breakpoint the anchors collapse into a dropdown that closes on
 * selection and on Escape.
 *
 * @returns The header element.
 */
export function LandingHeader() {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const { user } = useAuth();

  useEffect(() => {
    if (!isMenuOpen) return;
    const closeOnEscape = (event: KeyboardEvent): void => {
      if (event.key === "Escape") setIsMenuOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [isMenuOpen]);

  return (
    <header className="sticky top-0 z-40 border-b border-line/70 bg-canvas/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 w-full max-w-6xl items-center justify-between gap-2 px-4 sm:h-16 sm:px-6">
        <div className="flex items-center gap-10">
          <BrandLink />
          <nav aria-label="Điều hướng chính" className="hidden items-center gap-1 lg:flex">
            {LANDING_NAV_LINKS.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className="whitespace-nowrap rounded-full px-3 py-1.5 text-sm text-ink-soft transition-colors hover:bg-black/5 hover:text-ink"
              >
                {link.label}
              </Link>
            ))}
          </nav>
        </div>

        <div className="flex items-center gap-1.5 sm:gap-2">
          {user ? (
            <Link href={HOME_PATH} className={buttonStyles({ variant: "primary", className: "h-8 px-3.5 text-[13px] sm:h-9 sm:px-4 sm:text-sm" })}>
              Vào ứng dụng
            </Link>
          ) : (
            <>
              <Link href="/login" className={buttonStyles({ variant: "ghost", className: "hidden sm:inline-flex" })}>
                Đăng nhập
              </Link>
              <Link href="/register" className={buttonStyles({ variant: "primary", className: "h-8 px-3.5 text-[13px] sm:h-9 sm:px-4 sm:text-sm" })}>
                <span className="sm:hidden">Dùng thử</span>
                <span className="hidden sm:inline">Dùng thử miễn phí</span>
              </Link>
            </>
          )}
          <button
            type="button"
            aria-label={isMenuOpen ? "Đóng menu" : "Mở menu"}
            aria-expanded={isMenuOpen}
            aria-controls="landing-mobile-menu"
            onClick={() => setIsMenuOpen((open) => !open)}
            className={buttonStyles({ variant: "ghost", size: "icon-sm", className: "lg:hidden" })}
          >
            {isMenuOpen ? <X aria-hidden="true" className="h-4 w-4" /> : <Menu aria-hidden="true" className="h-4 w-4" />}
          </button>
        </div>
      </div>

      <nav
        id="landing-mobile-menu"
        aria-label="Điều hướng di động"
        className={cn("border-t border-line bg-canvas px-4 pb-4 pt-2 lg:hidden", !isMenuOpen && "hidden")}
      >
        <ul className="space-y-0.5">
          {LANDING_NAV_LINKS.map((link) => (
            <li key={link.href}>
              <Link
                href={link.href}
                onClick={() => setIsMenuOpen(false)}
                className="block rounded-lg px-3 py-2.5 text-sm text-ink-soft hover:bg-black/5 hover:text-ink"
              >
                {link.label}
              </Link>
            </li>
          ))}
          {!user && (
            <li className="pt-2 sm:hidden">
              <Link href="/login" className={buttonStyles({ variant: "secondary", className: "w-full" })}>
                Đăng nhập
              </Link>
            </li>
          )}
        </ul>
      </nav>
    </header>
  );
}
