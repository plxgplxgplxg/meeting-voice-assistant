"use client";

import React, { useMemo } from "react";
import { FolderKanban } from "lucide-react";
import { useProjectTrash } from "@/hooks/useProjectWorkspace";
import { TrashList } from "./TrashList";

/**
 * Trash tab for projects: restore or delete projects for good.
 *
 * @returns The project trash list.
 */
export function ProjectTrashPanel() {
  const { trash, restore, purge } = useProjectTrash();
  const entries = useMemo(
    () => trash.data?.map((project) => ({ ...project, title: project.name })),
    [trash.data]
  );

  return (
    <TrashList
      noun="dự án"
      icon={FolderKanban}
      entries={entries}
      isLoading={trash.isLoading}
      error={trash.error}
      onRetry={() => void trash.refetch()}
      onRestore={async (ids) => void (await Promise.all(ids.map((id) => restore.mutateAsync(id))))}
      onPurge={async (ids) => void (await Promise.all(ids.map((id) => purge.mutateAsync(id))))}
    />
  );
}
