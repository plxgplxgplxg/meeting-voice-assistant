"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { FolderKanban, LayoutList, Trash2 } from "lucide-react";
import { TabBar } from "@/components/ui/TabBar";
import type { Segment } from "@/components/ui/SegmentedControl";

export type LibraryTab = "meetings" | "projects" | "trash";

const TAB_ROUTES: Record<LibraryTab, string> = {
  meetings: "/meetings",
  projects: "/projects",
  trash: "/trash",
};

const TABS: readonly Segment<LibraryTab>[] = [
  { key: "meetings", label: "Bản ghi", icon: LayoutList },
  { key: "projects", label: "Dự án", icon: FolderKanban },
  { key: "trash", label: "Thùng rác", icon: Trash2 },
];

/**
 * Tab strip above the library pages (meetings, projects, trash) so the user can switch
 * between them without going back to the sidebar.
 *
 * @param props - The tab of the page that renders it.
 * @returns The tab bar with a hairline under the whole row.
 */
export function LibraryTabs({ active }: { active: LibraryTab }) {
  const router = useRouter();
  return (
    <div className="border-b border-line">
      <TabBar
        label="Thư viện"
        items={TABS}
        value={active}
        onChange={(key) => {
          if (key !== active) router.push(TAB_ROUTES[key]);
        }}
      />
    </div>
  );
}
