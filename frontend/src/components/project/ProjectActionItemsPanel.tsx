"use client";

import React from "react";
import Link from "next/link";
import { CheckSquare } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Spinner } from "@/components/ui/Spinner";
import { getErrorMessage } from "@/lib/api";
import { formatIsoDate } from "@/lib/utils";
import type { ProjectActionItem } from "@/types/api";

interface ProjectActionItemsPanelProps {
  items: ProjectActionItem[] | undefined;
  isLoading: boolean;
  error: unknown;
}

const STATUS_LABELS: Record<string, string> = {
  open: "Đang mở",
  in_progress: "Đang làm",
  done: "Hoàn thành",
};

/**
 * Action items gathered from every meeting of a project.
 *
 * @param props - The items and their loading state.
 * @returns The action items tab.
 */
export function ProjectActionItemsPanel({ items, isLoading, error }: ProjectActionItemsPanelProps) {
  if (isLoading) return <Spinner />;
  if (error) return <Alert>{getErrorMessage(error, "Không thể tải danh sách việc cần làm.")}</Alert>;
  if (!items || items.length === 0) return <EmptyState icon={CheckSquare} title="Chưa có việc cần làm" />;

  return (
    <Card padded={false} className="divide-y divide-line">
      {items.map((item) => (
        <Link
          key={item.id}
          href={`/meetings/${item.meeting_id}`}
          className="flex flex-col gap-1.5 px-4 py-3 transition-colors hover:bg-surface/70 sm:flex-row sm:items-center sm:gap-4"
        >
          <p className="min-w-0 flex-1 text-sm text-ink">{item.description}</p>
          <div className="flex shrink-0 flex-wrap items-center gap-2 text-xs text-ink-muted">
            {item.assignee && <span>{item.assignee}</span>}
            {item.due_date && <span className="tabular-nums">{formatIsoDate(item.due_date)}</span>}
            <Badge tone={item.status === "done" ? "success" : "neutral"}>{STATUS_LABELS[item.status] ?? item.status}</Badge>
          </div>
        </Link>
      ))}
    </Card>
  );
}
