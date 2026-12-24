"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, LogIn, Search, Sparkles } from "lucide-react";
import { usePathname, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { fetchApi } from "@/lib/api";
import type { Meeting } from "@/types/api";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { CommandPalette } from "@/components/meeting-centric/CommandPalette";
import { LanguageToggle } from "./LanguageToggle";
import { QuotaBadge } from "@/components/billing/QuotaBadge";
import { Button, buttonStyles } from "@/components/ui/Button";
import { useAuth } from "@/lib/auth-context";
import { AccountMenu } from "./AccountMenu";
import { BrandLink } from "./BrandLink";

interface TopBarProps {
  /** Whether the sidebar is shown; without it the brand and nav live here. */
  hasSidebar: boolean;
}

/**
 * Slim bar above the page: search, minutes used and the account menu.
 *
 * Below the ``md`` breakpoint (no sidebar) it also carries the brand and the nav row. Guests
 * who opened a share link see a login link instead of the account controls.
 *
 * @param props - Whether a sidebar is rendered next to it.
 * @returns The sticky bar.
 */
export function TopBar({ hasSidebar }: TopBarProps) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const shareToken = useSearchParams().get("share");
  const meetingId = pathname.match(/^\/meetings\/([0-9a-f-]{36})$/i)?.[1];
  const meeting = useQuery({
    queryKey: ["header-meeting", meetingId, shareToken],
    queryFn: () => fetchApi<Meeting>(`/meetings/${meetingId}`, { headers: shareToken ? { "X-Meeting-Share": shareToken } : {} }),
    enabled: Boolean(meetingId && (user || shareToken)),
  });
  const project = meeting.data?.project;
  const [searchOpen, setSearchOpen] = useState(false);
  const { t } = useI18n();
  useEffect(() => {
    if (!user) return;
    const open = (event: KeyboardEvent): void => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setSearchOpen((current) => !current);
      }
    };
    window.addEventListener("keydown", open);
    return () => window.removeEventListener("keydown", open);
  }, [user]);

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-canvas">
      <div className="flex h-14 items-center gap-3 px-4 sm:px-6">
        <div className={hasSidebar ? "sm:hidden" : undefined}>
          <BrandLink compactOnMobile />
        </div>

        {meetingId && meeting.data && (
          <nav aria-label="Vị trí cuộc họp" className="flex min-w-0 flex-1 items-center gap-2 text-sm text-ink">
            <Link href={project ? `/projects/${project.id}` : "/meetings"} aria-label="Quay lại" className="shrink-0 rounded-full p-2 hover:bg-surface">
              <ArrowLeft aria-hidden="true" className="h-4 w-4" />
            </Link>
            {project && <><Link href={`/projects/${project.id}`} className="hidden max-w-40 shrink-0 truncate text-ink-muted hover:text-ink md:block">{project.name}</Link><span aria-hidden="true" className="hidden md:inline">/</span></>}
            <h1 className="min-w-0 truncate font-medium">{meeting.data.title}</h1>
          </nav>
        )}
        <div className="ml-auto flex shrink-0 items-center gap-1.5 sm:gap-2">
          {user && <>
            <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setSearchOpen(true)} aria-label={t("search_ph")}>
              <Search aria-hidden="true" className="h-4 w-4" />
            </Button>
            <button type="button" onClick={() => setSearchOpen(true)} aria-label={t("search_ph")} aria-keyshortcuts="Control+K Meta+K"
              className="hidden h-9 w-64 items-center gap-2 rounded-full bg-surface px-3.5 text-sm text-ink-muted transition-colors hover:bg-surface-hover lg:flex">
              <Search aria-hidden="true" className="h-4 w-4 shrink-0" />
              <span className="truncate">{t("search_ph")}</span>
              <kbd className="ml-auto whitespace-nowrap font-sans text-xs" aria-hidden="true">Ctrl K</kbd>
            </button>
            <Link href="/assistant" aria-label={t("nav_assistant")} className="rounded-lg p-2 sm:hidden"><Sparkles className="h-4 w-4" /></Link>
            <div className="sm:hidden"><LanguageToggle /></div>
          </>}
          <div className="hidden sm:block"><QuotaBadge /></div>
          {user ? (
            <AccountMenu user={user} onLogout={logout} />
          ) : (
            <Link href="/login" className={buttonStyles({ variant: "primary" })}>
              <LogIn aria-hidden="true" className="h-4 w-4" />
              <span>Đăng nhập</span>
            </Link>
          )}
        </div>

        {user && searchOpen && <CommandPalette onClose={() => setSearchOpen(false)} />}

      </div>
    </header>
  );
}
