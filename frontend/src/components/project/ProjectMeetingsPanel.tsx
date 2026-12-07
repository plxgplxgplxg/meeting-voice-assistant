"use client";

import React from "react";
import Link from "next/link";
import { FileAudio, Unlink } from "lucide-react";
import { MeetingRow } from "@/components/dashboard/MeetingRow";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import type { Meeting } from "@/types/api";

interface ProjectMeetingsPanelProps {
  meetings: Meeting[];
  canEdit: boolean;
  onUnlink: (meeting: Meeting) => void;
}

/**
 * Meetings that belong to a project, with a way to detach each one.
 *
 * @param props - The meetings, whether the viewer may edit and the unlink callback.
 * @returns The meetings tab.
 */
export function ProjectMeetingsPanel({ meetings, canEdit, onUnlink }: ProjectMeetingsPanelProps) {
  if (meetings.length === 0) {
    return (
      <EmptyState
        icon={FileAudio}
        title="Dự án chưa có bản ghi"
        action={
          <Link href="/meetings" className="text-sm text-brand hover:underline">
            Tải lên bản ghi từ trang Bản Ghi
          </Link>
        }
      />
    );
  }

  return (
    <Card padded={false} className="overflow-hidden">
      <div className="divide-y divide-line">
        {meetings.map((meeting) => (
          <div key={meeting.id} className="flex items-center">
            <ul className="min-w-0 flex-1">
              <MeetingRow meeting={meeting} />
            </ul>
            {canEdit && (
              <Button
                variant="ghost"
                size="icon-sm"
                className="mr-3 shrink-0"
                aria-label={`Gỡ ${meeting.title} khỏi dự án`}
                onClick={() => onUnlink(meeting)}
              >
                <Unlink aria-hidden="true" className="h-4 w-4" />
              </Button>
            )}
          </div>
        ))}
      </div>
    </Card>
  );
}
