import { FolderKanban, LayoutList, Radio, Trash2, type LucideIcon } from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
  matches: (pathname: string) => boolean;
}

/** Top-level destinations shown in the sidebar (desktop) and the nav row (mobile). */
export const NAV_ITEMS: readonly NavItem[] = [
  {
    href: "/meetings",
    label: "Bản Ghi",
    icon: LayoutList,
    matches: (pathname) => pathname.startsWith("/meetings"),
  },
  {
    href: "/projects",
    label: "Dự Án",
    icon: FolderKanban,
    matches: (pathname) => pathname.startsWith("/projects"),
  },
  {
    href: "/live",
    label: "Thu Âm Trực Tiếp",
    icon: Radio,
    matches: (pathname) => pathname.startsWith("/live"),
  },
  {
    href: "/trash",
    label: "Thùng Rác",
    icon: Trash2,
    matches: (pathname) => pathname.startsWith("/trash"),
  },
];
