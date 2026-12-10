"use client";

import React, { useEffect } from "react";
import { ListTodo } from "lucide-react";
import { Badge, TONE_CLASSES, type Tone } from "@/components/ui/Badge";
import { Inset } from "@/components/ui/Card";
import { Spinner } from "@/components/ui/Spinner";
import { useActionItems, useUpdateActionItem } from "@/hooks/useSummary";
import { getErrorMessage } from "@/lib/api";
import { cn, formatIsoDate } from "@/lib/utils";
import type { ActionItemStatus } from "@/types/api";

interface ActionItemsPanelProps {
  meetingId: string;
  canEdit: boolean;
  targetTaskId?: string | null;
}

const statusTone = (status: ActionItemStatus): Tone => (status === "completed" ? "success" : "warning");

const statusLabel = (status: ActionItemStatus): string =>
  status === "completed" ? "Xong" : "Chờ Xử Lý";

/**
 * Checklist of action items extracted from a meeting.
 *
 * Users who can edit the meeting toggle an item between pending and done; viewers
 * see the status as a plain label.
 *
 * @param props - Meeting identifier and whether the viewer may change items.
 * @returns The action item list with loading, empty and error states.
 */
export function ActionItemsPanel({ meetingId, canEdit, targetTaskId }: ActionItemsPanelProps): React.JSX.Element {
  const { data: items, isLoading, isError, error } = useActionItems(meetingId);
  const updateItem = useUpdateActionItem(meetingId);
  const updatingId = updateItem.isPending ? updateItem.variables.id : null;

  const targetExists = items?.some((item) => item.id === targetTaskId);
  useEffect((): void => {
    if (!targetTaskId || !targetExists) return;
    const row = document.getElementById(`action-item-${targetTaskId}`);
    row?.focus({ preventScroll: true });
    row?.scrollIntoView({ block: "center", inline: "nearest" });
  }, [targetTaskId, targetExists]);

  return (
    <section>
      <div className="mb-3 flex items-center gap-2">
        <ListTodo aria-hidden="true" className="h-4 w-4 text-ink-muted" />
        <h3 className="text-sm font-medium text-ink">Việc Cần Làm</h3>
      </div>

      {isLoading && <Spinner className="text-ink-muted" />}

      {isError && (
        <p className="text-sm font-medium text-danger-ink">
          Không thể tải danh sách việc cần làm. {getErrorMessage(error, "")}
        </p>
      )}

      {updateItem.isError && (
        <p className="mb-2 text-sm font-medium text-danger-ink">
          {getErrorMessage(updateItem.error, "Không thể cập nhật việc cần làm.")}
        </p>
      )}

      {targetTaskId && items && !isError && !targetExists && (
        <p role="status" className="mb-2 text-sm text-ink-muted">Đầu việc không còn.</p>
      )}

      {!targetTaskId && items && items.length === 0 && <p className="text-sm text-ink-muted">Không có việc cần làm</p>}

      {items && items.length > 0 && (
        <ul className="space-y-2">
          {items.map((item) => (
            <Inset
              as="li"
              key={item.id}
              id={`action-item-${item.id}`}
              tabIndex={item.id === targetTaskId ? -1 : undefined}
              aria-current={item.id === targetTaskId ? "true" : undefined}
              className={cn(
                "flex items-start justify-between gap-3",
                item.id === targetTaskId && "ring-2 ring-accent"
              )}
            >
              <div className="space-y-1">
                <span className="block text-sm font-medium text-ink">{item.description}</span>
                <span className="text-[13px] text-ink-muted">
                  Phụ trách: <strong className="font-medium text-ink-soft">{item.assignee}</strong>
                </span>
                {item.due_date && (
                  <span className="block text-[13px] text-ink-muted">
                    Hạn: <strong className="font-medium text-ink-soft">{formatIsoDate(item.due_date)}</strong>
                  </span>
                )}
              </div>

              {canEdit ? (
                <button
                  type="button"
                  onClick={() =>
                    updateItem.mutate({
                      id: item.id,
                      status: item.status === "completed" ? "pending" : "completed",
                    })
                  }
                  disabled={updatingId === item.id}
                  aria-pressed={item.status === "completed"}
                  title={
                    item.status === "completed"
                      ? "Bấm để đánh dấu chưa xong"
                      : "Bấm để đánh dấu đã xong"
                  }
                  className={cn(
                    "flex min-h-6 shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium transition hover:brightness-95 disabled:opacity-60",
                    TONE_CLASSES[statusTone(item.status)]
                  )}
                >
                  {updatingId === item.id && <Spinner className="h-3 w-3" />}
                  {statusLabel(item.status)}
                </button>
              ) : (
                <Badge tone={statusTone(item.status)} className="shrink-0">
                  {statusLabel(item.status)}
                </Badge>
              )}
            </Inset>
          ))}
        </ul>
      )}
    </section>
  );
}
