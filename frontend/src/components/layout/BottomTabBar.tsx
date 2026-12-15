"use client";

import Link from "next/link";
import { Plus } from "lucide-react";
import { usePathname } from "next/navigation";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { NAV_ITEMS } from "./navigation";

/** Show the primary destinations and creation shortcut on small screens. */
export function BottomTabBar() {
  const { t } = useI18n();
  const pathname = usePathname();
  const items = [NAV_ITEMS[0], NAV_ITEMS[1], { href: "/home?new=1", label: "new_short" as const, icon: Plus }, NAV_ITEMS[3], NAV_ITEMS[2]];
  return (
    <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-canvas pb-[env(safe-area-inset-bottom)] sm:hidden">
      {items.map(({ href, label, icon: Icon }) => (
        <Link key={href} href={href} aria-current={pathname.startsWith(href) ? "page" : undefined}
          className="flex min-h-14 flex-col items-center justify-center gap-1 px-1 text-center text-xs text-ink-soft aria-[current=page]:font-semibold aria-[current=page]:text-ink">
          <Icon aria-hidden="true" className="h-5 w-5" />
          {t(label)}
        </Link>
      ))}
    </nav>
  );
}
