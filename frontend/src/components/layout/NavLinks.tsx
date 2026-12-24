"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { cn } from "@/lib/utils";
import { NAV_ITEMS, type NavItem } from "./navigation";

interface NavLinksProps {
  orientation: "vertical" | "horizontal";
  collapsed?: boolean;
  items?: readonly NavItem[];
}

/**
 * Navigation links shared by the sidebar and the mobile nav row.
 *
 * In the collapsed sidebar only the icons remain; the label stays available as ``title`` and
 * ``aria-label``.
 *
 * @param props - Layout direction, whether labels are hidden and the destinations.
 * @returns The nav element.
 */
export function NavLinks({ orientation, collapsed = false, items = NAV_ITEMS }: NavLinksProps) {
  const pathname = usePathname();
  const { t } = useI18n();
  const isVertical = orientation === "vertical";

  return (
    <nav
      className={cn(
        "flex gap-1",
        isVertical ? "flex-col" : "-mx-1 w-full items-center overflow-x-auto"
      )}
    >
      {items.map(({ href, label, icon: Icon }) => {
        const active = pathname === href || pathname.startsWith(href + "/");
        return (
          <Link
            key={href}
            href={href}
            title={t(label)}
            aria-label={t(label)}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex h-9 items-center gap-2.5 whitespace-nowrap rounded-lg text-sm transition-colors",
              collapsed ? "w-9 justify-center" : "px-3",
              !isVertical && "rounded-full px-3.5",
              active ? "bg-surface font-medium text-ink" : "text-ink-soft hover:bg-black/5 hover:text-ink"
            )}
          >
            <Icon aria-hidden="true" className="h-4 w-4 shrink-0" />
            {!collapsed && <span className="hidden lg:inline">{t(label)}</span>}
          </Link>
        );
      })}
    </nav>
  );
}
