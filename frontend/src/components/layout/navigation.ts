import { ClipboardList, FolderKanban, House, LayoutList, Sparkles, Trash2, type LucideIcon } from "lucide-react";
import type { I18nKey } from "@/lib/i18n";

export interface NavItem {
  href: string;
  label: I18nKey;
  icon: LucideIcon;
}

/** Destination order shared by the app sidebar and bottom navigation. */
export const NAV_ITEMS: readonly NavItem[] = [
  { href: "/home", label: "nav_home", icon: House },
  { href: "/meetings", label: "nav_meetings", icon: LayoutList },
  { href: "/projects", label: "nav_projects", icon: FolderKanban },
  { href: "/tasks", label: "nav_tasks", icon: ClipboardList },
  { href: "/assistant", label: "nav_assistant", icon: Sparkles },
];

/** Rarely used destination, kept at the bottom of the sidebar and in the account menu. */
export const TRASH_ITEM: NavItem = { href: "/trash", label: "trash", icon: Trash2 };
