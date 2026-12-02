import { LayoutList, Radio, type LucideIcon } from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
  matches: (pathname: string) => boolean;
}

/** Top-level destinations shown in the sidebar (desktop) and the nav row (mobile). */
export const NAV_ITEMS: readonly NavItem[] = [
  {
    href: "/",
    label: "Cuộc Họp & Dự Án",
    icon: LayoutList,
    matches: (pathname) => pathname === "/" || pathname.startsWith("/meetings"),
  },
  {
    href: "/live",
    label: "Thu Âm Trực Tiếp",
    icon: Radio,
    matches: (pathname) => pathname.startsWith("/live"),
  },
];
