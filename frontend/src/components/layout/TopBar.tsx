"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, LogIn, LogOut } from "lucide-react";
import { usePathname, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { fetchApi } from "@/lib/api";
import type { Meeting } from "@/types/api";
import { getProject, listProjects } from "@/lib/api/projects";
import { UserAvatar } from "@/components/profile/UserAvatar";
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
  const pathname = usePathname();
  const shareToken = useSearchParams().get("share");
  const meetingId = pathname.match(/^\/meetings\/([0-9a-f-]{36})$/i)?.[1];
  const meeting = useQuery({
    queryKey: ["header-meeting", meetingId, shareToken],
    queryFn: () => fetchApi<Meeting>(`/meetings/${meetingId}`, { headers: shareToken ? { "X-Meeting-Share": shareToken } : {} }),
    enabled: Boolean(meetingId && (user || shareToken)),
  });
  const project = useQuery({
    queryKey: ["meeting-project", user?.id, meetingId],
    queryFn: async () => {
      const projects = await listProjects();
      const details = await Promise.allSettled(projects.map((item) => getProject(item.id)));
      return details.flatMap((item) => item.status === "fulfilled" ? [item.value] : [])
        .find((item) => item.meetings.some((record) => record.id === meetingId))?.project ?? null;
    },
    enabled: Boolean(meetingId && user),
  });

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-canvas">
      <div className="flex min-h-14 flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2 sm:px-6">
        <div className={hasSidebar ? "md:hidden" : undefined}>
          <BrandLink compactOnMobile />
        </div>

        {meetingId && meeting.data && (
          <nav aria-label="Vị trí bản ghi" className="flex min-w-0 items-center gap-2 text-sm text-ink">
            <Link href={project.data ? `/projects/${project.data.id}` : "/meetings"} aria-label="Quay lại" className="shrink-0 rounded-full p-2 hover:bg-surface">
              <ArrowLeft aria-hidden="true" className="h-4 w-4" />
            </Link>
            {project.data && <><Link href={`/projects/${project.data.id}`} className="max-w-40 truncate text-ink-muted hover:text-ink">{project.data.name}</Link><span aria-hidden="true">/</span></>}
            <h1 className="max-w-48 truncate font-medium sm:max-w-72">{meeting.data.title}</h1>
          </nav>
        )}
        <div className="ml-auto flex items-center gap-2">
          <QuotaBadge />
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

        {user && hasSidebar && (
          <div className="order-last w-full md:hidden">
            <NavLinks orientation="horizontal" />
          </div>
        )}
      </div>
    </header>
  );
}
