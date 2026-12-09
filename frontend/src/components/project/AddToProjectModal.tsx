"use client";

import React, { useState } from "react";
import { FolderKanban } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { Spinner } from "@/components/ui/Spinner";
import { useLinkMeetings } from "@/hooks/useProjectWorkspace";
import { useProjects } from "@/hooks/useProjects";
import { getErrorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

interface AddToProjectModalProps {
  meetingIds: readonly string[];
  onClose: () => void;
  onAdded: (projectName: string, count: number) => void;
}

/**
 * Choose the project that receives the selected meetings (only projects the user may edit).
 *
 * @param props - The meetings to add, the close handler and a callback after success.
 * @returns The dialog with the project list.
 */
export function AddToProjectModal({ meetingIds, onClose, onAdded }: AddToProjectModalProps) {
  const projects = useProjects();
  const link = useLinkMeetings();
  const [projectId, setProjectId] = useState<string | null>(null);
  const editable = (projects.data ?? []).filter((project) => project.my_role === "owner" || project.my_role === "editor");

  const renderList = () => {
    if (projects.isLoading) return <Spinner className="mx-auto text-ink-muted" />;
    if (projects.isError) return <Alert>{getErrorMessage(projects.error, "Không thể tải dự án.")}</Alert>;
    if (editable.length === 0) {
      return <p className="py-6 text-center text-sm text-ink-muted">Bạn chưa có dự án nào có quyền chỉnh sửa. Hãy tạo dự án ở tab Dự án.</p>;
    }
    return (
      <ul className="max-h-64 divide-y divide-line overflow-y-auto rounded-xl border border-line">
        {editable.map((project) => (
          <li key={project.id}>
            <label
              className={cn(
                "flex cursor-pointer items-center gap-3 px-3 py-2.5 hover:bg-surface/70",
                projectId === project.id && "bg-brand-light/50"
              )}
            >
              <input
                type="radio"
                name="target-project"
                className="h-4 w-4 shrink-0 cursor-pointer accent-brand"
                checked={projectId === project.id}
                onChange={() => setProjectId(project.id)}
              />
              <FolderKanban aria-hidden="true" className="h-4 w-4 shrink-0 text-ink-muted" />
              <span className="min-w-0 flex-1 truncate text-sm text-ink">{project.name}</span>
              <span className="shrink-0 text-xs text-ink-muted">{project.meetings_count} bản ghi</span>
            </label>
          </li>
        ))}
      </ul>
    );
  };

  const submit = (): void => {
    const target = editable.find((project) => project.id === projectId);
    if (!target) return;
    link.mutate(
      { projectId: target.id, meetingIds },
      { onSuccess: (count) => onAdded(target.name, count) }
    );
  };

  return (
    <Modal title={`Thêm ${meetingIds.length} bản ghi vào dự án`} onClose={onClose}>
      <div className="space-y-3 pt-1">
        {link.isError && <Alert>{getErrorMessage(link.error, "Không thể thêm bản ghi vào dự án.")}</Alert>}
        {renderList()}
        <ModalActions>
          <Button variant="ghost" onClick={onClose}>
            Hủy
          </Button>
          <Button variant="primary" disabled={projectId === null} loading={link.isPending} onClick={submit}>
            Thêm vào dự án
          </Button>
        </ModalActions>
      </div>
    </Modal>
  );
}
