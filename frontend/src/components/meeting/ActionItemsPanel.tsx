"use client";

import React from "react";
import { ListTodo, Loader2 } from "lucide-react";
import { useActionItems, useUpdateActionItem } from "@/hooks/useSummary";
import { getErrorMessage } from "@/lib/api";
import type { ActionItemStatus } from "@/types/api";

interface ActionItemsPanelProps {
  meetingId: string;
  canEdit: boolean;
}

const statusClasses = (status: ActionItemStatus): string =>
  status === "completed"
    ? "bg-emerald-100 text-emerald-800"
    : "bg-amber-100 text-amber-800";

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
export function ActionItemsPanel({ meetingId, canEdit }: ActionItemsPanelProps) {
  const { data: items, isLoading, isError, error } = useActionItems(meetingId);
  const updateItem = useUpdateActionItem(meetingId);
  const updatingId = updateItem.isPending ? updateItem.variables.id : null;

  return (
    <section>
      <div className="flex items-center gap-2 mb-3">
        <ListTodo className="w-4 h-4 text-emerald-600" />
        <h3 className="text-sm font-bold text-slate-900">Việc Cần Làm</h3>
      </div>

      {isLoading && (
        <Loader2 className="w-4 h-4 animate-spin text-emerald-600" />
      )}

      {isError && (
        <p className="text-sm font-medium text-rose-700">
          {getErrorMessage(error, "Không thể tải danh sách việc cần làm.")}
        </p>
      )}

      {updateItem.isError && (
        <p className="mb-2 text-sm font-medium text-rose-700">
          {getErrorMessage(updateItem.error, "Không thể cập nhật việc cần làm.")}
        </p>
      )}

      {items && items.length === 0 && (
        <p className="text-sm text-slate-600">Không có việc cần làm</p>
      )}

      {items && items.length > 0 && (
        <ul className="space-y-2">
          {items.map((item) => (
            <li
              key={item.id}
              className="p-3 rounded-xl border border-slate-200 bg-slate-50 flex items-start justify-between gap-3"
            >
              <div className="space-y-1">
                <span className="text-sm font-semibold text-slate-900 block">
                  {item.description}
                </span>
                <span className="text-xs text-slate-600">
                  Phụ trách: <strong className="text-slate-800">{item.assignee}</strong>
                </span>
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
                  className={`px-2 py-0.5 rounded-full text-xs font-bold shrink-0 flex items-center gap-1 transition hover:brightness-95 disabled:opacity-60 ${statusClasses(item.status)}`}
                >
                  {updatingId === item.id && <Loader2 className="w-3 h-3 animate-spin" />}
                  {statusLabel(item.status)}
                </button>
              ) : (
                <span
                  className={`px-2 py-0.5 rounded-full text-xs font-bold shrink-0 ${statusClasses(item.status)}`}
                >
                  {statusLabel(item.status)}
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
