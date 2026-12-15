"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { FolderKanban, LayoutList, Trash2 } from "lucide-react";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { TabBar } from "@/components/ui/TabBar";
import type { Segment } from "@/components/ui/SegmentedControl";

export type LibraryTab = "meetings" | "projects" | "trash";

const TAB_ROUTES: Record<LibraryTab, string> = {
  meetings: "/meetings",
  projects: "/projects",
  trash: "/trash",
};

/**
 * Tab strip above the library pages (meetings, projects, trash) so the user can switch
 * between them without going back to the sidebar.
 *
 * @param props - The tab of the page that renders it.
 * @returns The tab bar with a hairline under the whole row.
 */
export function LibraryTabs({ active }: { active: LibraryTab }) {
  const router = useRouter();
  const { t, locale } = useI18n();
  const tabs: readonly Segment<LibraryTab>[] = [
    { key: "meetings", label: t("nav_meetings"), icon: LayoutList },
    { key: "projects", label: t("nav_projects"), icon: FolderKanban },
    { key: "trash", label: t("trash"), icon: Trash2 },
  ];
  return (
    <div className="border-b border-line">
      <TabBar
        label={locale === "vi" ? "Thư viện" : "Library"}
        items={tabs}
        value={active}
        onChange={(key) => {
          if (key !== active) router.push(TAB_ROUTES[key]);
        }}
      />
    </div>
  );
}
