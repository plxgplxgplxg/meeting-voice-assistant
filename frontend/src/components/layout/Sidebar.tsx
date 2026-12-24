"use client";

import React from "react";
import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";
import { BrandLink } from "./BrandLink";
import { LanguageToggle } from "./LanguageToggle";
import { NavLinks } from "./NavLinks";
import { TRASH_ITEM } from "./navigation";

const SECONDARY_ITEMS = [TRASH_ITEM];

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
}

/**
 * Desktop navigation rail, collapsible to an icon-only strip with the toggle beside the logo.
 *
 * Hidden below the ``md`` breakpoint, where the nav row inside the top bar takes over.
 *
 * @param props - Collapsed state and the toggle handler.
 * @returns The sticky sidebar.
 */
export function Sidebar({ collapsed, onToggle }: SidebarProps) {
  return (
    <aside
      className={cn(
        "sticky top-0 hidden h-screen shrink-0 flex-col border-r border-line bg-canvas py-4 transition-[width] duration-200 sm:flex",
        collapsed ? "w-16 items-center px-2" : "w-16 items-center px-2 lg:w-[236px] lg:items-stretch lg:px-3"
      )}
    >
      <div className={cn("hidden lg:flex", "mb-6 flex items-center", collapsed ? "flex-col gap-3" : "h-9 justify-between px-2")}>
        <BrandLink iconOnly={collapsed} />
        <Button
          variant="ghost"
          size="icon-sm"
          onClick={onToggle}
          aria-label={collapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
          title={collapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
          aria-expanded={!collapsed}
        >
          {collapsed ? (
            <PanelLeftOpen aria-hidden="true" className="h-4 w-4" />
          ) : (
            <PanelLeftClose aria-hidden="true" className="h-4 w-4" />
          )}
        </Button>
      </div>

      <NavLinks orientation="vertical" collapsed={collapsed} />
      <div className="mt-auto space-y-2">
        <NavLinks orientation="vertical" collapsed={collapsed} items={SECONDARY_ITEMS} />
        <LanguageToggle />
      </div>
    </aside>
  );
}
