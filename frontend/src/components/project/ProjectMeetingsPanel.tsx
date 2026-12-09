"use client";

import React from "react";
import { FileAudio, Plus, Unlink } from "lucide-react";
import { MeetingRow } from "@/components/dashboard/MeetingRow";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import type { Meeting } from "@/types/api";

interface ProjectMeetingsPanelProps {
  meetings: Meeting[];
  canEdit: boolean;
  onUnlink: (meeting: Meeting) => void;
  onAdd: () => void;
}

/**
 * Meetings that belong to a project, with a way to detach each one.
 *
 * @param props - The meetings, whether the viewer may edit, and the unlink and add callbacks.
 * @returns The meetings tab.
 */
export function ProjectMeetingsPanel({ meetings, canEdit, onUnlink, onAdd }: ProjectMeetingsPanelProps) {
  if (meetings.length === 0) {
    return (
      <EmptyState
        icon={FileAudio}
        title="Dự án chưa có bản ghi"
        action={
          canEdit ? (
            <Button variant="primary" onClick={onAdd}>
              <Plus aria-hidden="true" className="h-4 w-4" />
              Thêm bản ghi
            </Button>
          ) : undefined
        }
      />
    );
  }

  return (
    <div className="space-y-3">
      {canEdit && (
        <div className="flex justify-end">
          <Button onClick={onAdd}>
            <Plus aria-hidden="true" className="h-4 w-4" />
            Thêm bản ghi
          </Button>
        </div>
      )}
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
    </div>
  );
}
