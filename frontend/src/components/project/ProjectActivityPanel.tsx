"use client";

import React from "react";
import { History } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Spinner } from "@/components/ui/Spinner";
import { getErrorMessage } from "@/lib/api";
import { describeActivity } from "@/lib/project-roles";
import type { ProjectActivity } from "@/types/api";

interface ProjectActivityPanelProps {
  activities: ProjectActivity[] | undefined;
  isLoading: boolean;
  error: unknown;
}

/**
 * Chronological feed of what happened in a project.
 *
 * @param props - The feed and its loading state.
 * @returns The activity tab.
 */
export function ProjectActivityPanel({ activities, isLoading, error }: ProjectActivityPanelProps) {
  if (isLoading) return <Spinner />;
  if (error) return <Alert>{getErrorMessage(error, "Không thể tải hoạt động.")}</Alert>;
  if (!activities || activities.length === 0) return <EmptyState icon={History} title="Chưa có hoạt động" />;

  return (
    <Card padded={false} className="divide-y divide-line">
      {activities.map((entry) => (
        <div key={entry.id} className="flex flex-col gap-0.5 px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
          <p className="text-sm text-ink">
            <span className="font-medium">{entry.actor_name ?? "Hệ thống"}</span>{" "}
            <span className="text-ink-soft">{describeActivity(entry.action, entry.payload)}</span>
          </p>
          <time dateTime={entry.created_at} className="shrink-0 text-xs tabular-nums text-ink-muted">
            {new Date(entry.created_at).toLocaleString("vi-VN")}
          </time>
        </div>
      ))}
    </Card>
  );
}
