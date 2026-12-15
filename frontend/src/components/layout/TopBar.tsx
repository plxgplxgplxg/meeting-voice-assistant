"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, LogIn, LogOut, Search, Sparkles } from "lucide-react";
import { usePathname, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { fetchApi } from "@/lib/api";
import type { Meeting } from "@/types/api";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { CommandPalette } from "@/components/meeting-centric/CommandPalette";
import { LanguageToggle } from "./LanguageToggle";
import { UserAvatar } from "@/components/profile/UserAvatar";
import { QuotaBadge } from "@/components/billing/QuotaBadge";
import { Button, buttonStyles } from "@/components/ui/Button";
import { useAuth } from "@/lib/auth-context";
import { BrandLink } from "./BrandLink";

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
      <div className="flex min-h-14 flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2 sm:px-6">
        <div className={hasSidebar ? "sm:hidden" : undefined}>
          <BrandLink compactOnMobile />
        </div>

        {meetingId && meeting.data && (
          <nav aria-label="Vị trí cuộc họp" className="flex min-w-0 items-center gap-2 text-sm text-ink">
            <Link href={project ? `/projects/${project.id}` : "/meetings"} aria-label="Quay lại" className="shrink-0 rounded-full p-2 hover:bg-surface">
              <ArrowLeft aria-hidden="true" className="h-4 w-4" />
            </Link>
            {project && <><Link href={`/projects/${project.id}`} className="max-w-40 truncate text-ink-muted hover:text-ink">{project.name}</Link><span aria-hidden="true">/</span></>}
            <h1 className="max-w-48 truncate font-medium sm:max-w-72">{meeting.data.title}</h1>
          </nav>
        )}
        <div className="ml-auto flex items-center gap-2">
          {user && <>
            <div className="flex items-center">
              <Button variant="ghost" onClick={() => setSearchOpen(true)}
                aria-label={t("search_ph")} aria-keyshortcuts="Control+K Meta+K">
                <Search aria-hidden="true" className="h-4 w-4" />
                <span className="hidden lg:inline">{t("search_ph")}</span>
              </Button>
              <kbd className="hidden pr-2 text-xs text-ink-muted lg:inline" aria-hidden="true">Ctrl K</kbd>
            </div>
            <Link href="/assistant" aria-label={t("nav_assistant")} className="rounded-lg p-2 sm:hidden"><Sparkles className="h-4 w-4" /></Link>
            <div className="sm:hidden"><LanguageToggle /></div>
          </>}
          <div className="hidden xl:block"><QuotaBadge /></div>
          {user ? (
            <>
              <Link
                href="/settings/profile"
                title="Cài đặt tài khoản"
                className={buttonStyles({ variant: "secondary", size: "md" })}
              >
                <UserAvatar name={user.full_name || user.email} url={user.avatar_url} />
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

        {user && searchOpen && <CommandPalette onClose={() => setSearchOpen(false)} />}

      </div>
    </header>
  );
}
