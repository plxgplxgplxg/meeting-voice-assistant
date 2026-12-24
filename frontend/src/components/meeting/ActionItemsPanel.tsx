"use client";

import React, { useEffect } from "react";
import { Spinner } from "@/components/ui/Spinner";
import { useActionItems, useUpdateActionItem } from "@/hooks/useSummary";
import { getErrorMessage } from "@/lib/api";
import { cn, formatIsoDate } from "@/lib/utils";

interface ActionItemsPanelProps {
  meetingId: string;
  canEdit: boolean;
  targetTaskId?: string | null;
}

/**
 * Checklist of action items extracted from a meeting.
 *
 * Users who can edit the meeting toggle an item between pending and done; viewers
 * see a read-only box.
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
      <h3 className="mb-1.5 text-sm font-semibold text-ink">Việc cần làm</h3>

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
        <ul className="-mx-2 space-y-0.5">
          {items.map((item) => {
            const isDone = item.status === "completed";
            const meta = [item.assignee, item.due_date && `hạn ${formatIsoDate(item.due_date)}`].filter(Boolean).join(", ");
            return (
              <li
                key={item.id}
                id={`action-item-${item.id}`}
                tabIndex={item.id === targetTaskId ? -1 : undefined}
                aria-current={item.id === targetTaskId ? "true" : undefined}
                className={cn("rounded-lg px-2 py-1.5", item.id === targetTaskId && "ring-2 ring-accent")}
              >
                <label className={cn("flex items-start gap-2.5", canEdit && "cursor-pointer")}>
                  <input
                    type="checkbox"
                    checked={isDone}
                    disabled={!canEdit || updatingId === item.id}
                    onChange={() => updateItem.mutate({ id: item.id, status: isDone ? "pending" : "completed" })}
                    className="mt-1 h-4 w-4 shrink-0 accent-ink"
                  />
                  <span className="min-w-0 text-sm leading-relaxed">
                    <span className={cn("block text-ink", isDone && "text-ink-muted line-through")}>{item.description}</span>
                    {meta && <span className="block text-[13px] text-ink-muted">{meta}</span>}
                  </span>
                </label>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
