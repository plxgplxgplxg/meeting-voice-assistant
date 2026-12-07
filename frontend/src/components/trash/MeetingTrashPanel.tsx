"use client";

import React from "react";
import { FileAudio } from "lucide-react";
import { useMeetingTrash } from "@/hooks/useMeetingTrash";
import { formatDuration } from "@/lib/utils";
import { TrashList } from "./TrashList";

/**
 * Trash tab for meetings: restore or delete recordings for good.
 *
 * @returns The meeting trash list.
 */
export function MeetingTrashPanel() {
  const { trash, restore, purge } = useMeetingTrash();

  return (
    <TrashList
      noun="bản ghi"
      icon={FileAudio}
      entries={trash.data}
      isLoading={trash.isLoading}
      error={trash.error}
      onRetry={() => void trash.refetch()}
      renderMeta={(meeting) => <span>{formatDuration(meeting.duration_seconds || 0)}</span>}
      onRestore={async (ids) => void (await restore.mutateAsync(ids))}
      onPurge={async (ids) => void (await purge.mutateAsync(ids))}
    />
  );
}
