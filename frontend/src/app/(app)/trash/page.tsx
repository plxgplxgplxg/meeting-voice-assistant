"use client";

import React, { Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { FileAudio, FolderKanban } from "lucide-react";
import { LibraryTabs } from "@/components/trash/LibraryTabs";
import { MeetingTrashPanel } from "@/components/trash/MeetingTrashPanel";
import { ProjectTrashPanel } from "@/components/trash/ProjectTrashPanel";
import { PageHeader } from "@/components/ui/PageHeader";
import { SegmentedControl, type Segment } from "@/components/ui/SegmentedControl";

type TrashKind = "meetings" | "projects";

const KINDS: readonly Segment<TrashKind>[] = [
  { key: "meetings", label: "Bản ghi", icon: FileAudio },
  { key: "projects", label: "Dự án", icon: FolderKanban },
];

/**
 * Trash for meetings and projects. The selected kind lives in the URL (``?tab=projects``) so a
 * reload or a link opens the same list.
 *
 * @returns The page wrapped in a Suspense boundary required by ``useSearchParams``.
 */
export default function TrashPage() {
  return (
    <Suspense fallback={null}>
      <Trash />
    </Suspense>
  );
}

function Trash() {
  const router = useRouter();
  const kind: TrashKind = useSearchParams().get("tab") === "projects" ? "projects" : "meetings";

  return (
    <div className="space-y-6">
      <PageHeader title="Thùng Rác" />
      <LibraryTabs active="trash" />
      <SegmentedControl
        semantics="tabs"
        items={KINDS}
        value={kind}
        onChange={(next) => router.replace(next === "projects" ? "/trash?tab=projects" : "/trash")}
      />
      {kind === "projects" ? <ProjectTrashPanel /> : <MeetingTrashPanel />}
    </div>
  );
}
