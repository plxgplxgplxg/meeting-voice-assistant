"use client";

import React, { useState } from "react";
import { ArrowRightLeft, Copy, LogOut, Trash2 } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { TextAreaField, TextField } from "@/components/ui/Field";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import type { useProjectActions } from "@/hooks/useProjectWorkspace";
import { getErrorMessage } from "@/lib/api";
import type { Project, ProjectMember } from "@/types/api";

interface ProjectSettingsPanelProps {
  project: Project;
  members: ProjectMember[];
  isOwner: boolean;
  canEdit: boolean;
  actions: ReturnType<typeof useProjectActions>;
  onDuplicated: (projectId: string) => void;
  onGone: () => void;
}

type PendingAction = "delete" | "leave" | "transfer" | null;

function RenameForm({ project, actions }: Pick<ProjectSettingsPanelProps, "project" | "actions">) {
  const [name, setName] = useState(project.name);
  const [description, setDescription] = useState(project.description ?? "");
  const [message, setMessage] = useState<{ tone: "success" | "danger"; text: string } | null>(null);
  const unchanged = name.trim() === project.name && description.trim() === (project.description ?? "");

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    setMessage(null);
    actions.update.mutate(
      { name: name.trim(), description: description.trim() || null },
      {
        onSuccess: () => setMessage({ tone: "success", text: "Đã lưu thông tin dự án." }),
        onError: (error: unknown) => setMessage({ tone: "danger", text: getErrorMessage(error, "Không thể lưu thay đổi.") }),
      }
    );
  };

  return (
    <Card className="space-y-4 p-4 sm:p-5">
      <h3 className="text-sm font-medium text-ink">Thông tin dự án</h3>
      <form onSubmit={submit} className="space-y-4">
        <TextField label="Tên dự án" value={name} maxLength={120} required onChange={(event) => setName(event.target.value)} />
        <TextAreaField label="Mô tả" value={description} rows={3} maxLength={1000} onChange={(event) => setDescription(event.target.value)} />
        {message && <Alert tone={message.tone}>{message.text}</Alert>}
        <Button type="submit" variant="primary" loading={actions.update.isPending} disabled={unchanged || !name.trim()}>
          Lưu thay đổi
        </Button>
      </form>
    </Card>
  );
}

/**
 * Project settings: rename, duplicate, hand over ownership, leave or delete.
 *
 * @param props - The project, the viewer's rights and the shared mutations.
 * @returns The settings tab.
 */
export function ProjectSettingsPanel({ project, members, isOwner, canEdit, actions, onDuplicated, onGone }: ProjectSettingsPanelProps) {
  const [pending, setPending] = useState<PendingAction>(null);
  const [transferTo, setTransferTo] = useState("");
  const [error, setError] = useState<string | null>(null);
  const candidates = members.filter((member) => member.role !== "owner");

  const fail = (fallback: string) => (cause: unknown) => {
    setPending(null);
    setError(getErrorMessage(cause, fallback));
  };

  const confirm = () => {
    setError(null);
    if (pending === "delete") actions.remove.mutate(undefined, { onSuccess: onGone, onError: fail("Không thể xóa dự án.") });
    if (pending === "leave") actions.leave.mutate(undefined, { onSuccess: onGone, onError: fail("Không thể rời dự án.") });
    if (pending === "transfer") {
      actions.transfer.mutate(transferTo, {
        onSuccess: () => setPending(null),
        onError: fail("Không thể chuyển quyền sở hữu."),
      });
    }
  };

  const duplicate = () => {
    setError(null);
    actions.duplicate.mutate(undefined, {
      onSuccess: (copy) => onDuplicated(copy.id),
      onError: fail("Không thể nhân bản dự án."),
    });
  };

  const busy = actions.remove.isPending || actions.leave.isPending || actions.transfer.isPending;

  return (
    <div className="space-y-4">
      {error && <Alert>{error}</Alert>}
      {canEdit && <RenameForm project={project} actions={actions} />}

      {canEdit && (
        <Card className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
          <div>
            <h3 className="text-sm font-medium text-ink">Nhân bản dự án</h3>
            <p className="text-xs text-ink-muted sm:text-sm">Tạo dự án mới với các bản ghi bạn có quyền chỉnh sửa. Thành viên không được sao chép.</p>
          </div>
          <Button onClick={duplicate} loading={actions.duplicate.isPending}>
            <Copy aria-hidden="true" className="h-4 w-4" />
            Nhân bản
          </Button>
        </Card>
      )}

      {isOwner && (
        <Card className="space-y-3 p-4 sm:p-5">
          <div>
            <h3 className="text-sm font-medium text-ink">Chuyển quyền sở hữu</h3>
            <p className="text-xs text-ink-muted sm:text-sm">Bạn sẽ trở thành biên tập viên của dự án.</p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <select
              aria-label="Chủ sở hữu mới"
              value={transferTo}
              onChange={(event) => setTransferTo(event.target.value)}
              className="h-10 min-w-0 flex-1 rounded-xl border border-black/10 bg-white px-3 text-sm text-ink outline-none focus:border-ink/60"
            >
              <option value="">Chọn thành viên</option>
              {candidates.map((member) => (
                <option key={member.user_id} value={member.user_id}>
                  {member.full_name} ({member.email})
                </option>
              ))}
            </select>
            <Button disabled={!transferTo} onClick={() => setPending("transfer")}>
              <ArrowRightLeft aria-hidden="true" className="h-4 w-4" />
              Chuyển quyền
            </Button>
          </div>
        </Card>
      )}

      <Card className="flex flex-col gap-3 border border-danger/30 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
        <div>
          <h3 className="text-sm font-medium text-ink">{isOwner ? "Xóa dự án" : "Rời dự án"}</h3>
          <p className="text-xs text-ink-muted sm:text-sm">
            {isOwner
              ? "Dự án được chuyển vào thùng rác và giữ 30 ngày trước khi xóa vĩnh viễn. Bản ghi không bị xóa."
              : "Bạn sẽ không còn truy cập dự án này nữa."}
          </p>
        </div>
        {isOwner ? (
          <Button variant="danger-outline" onClick={() => setPending("delete")}>
            <Trash2 aria-hidden="true" className="h-4 w-4" />
            Xóa dự án
          </Button>
        ) : (
          <Button variant="danger-outline" onClick={() => setPending("leave")}>
            <LogOut aria-hidden="true" className="h-4 w-4" />
            Rời dự án
          </Button>
        )}
      </Card>

      {pending && (
        <ConfirmDialog
          title={pending === "delete" ? "Xóa dự án?" : pending === "leave" ? "Rời dự án?" : "Chuyển quyền sở hữu?"}
          description={
            pending === "delete"
              ? `"${project.name}" sẽ được chuyển vào thùng rác.`
              : pending === "leave"
                ? `Bạn sẽ rời khỏi "${project.name}".`
                : "Người được chọn sẽ trở thành chủ sở hữu và bạn chỉ còn quyền biên tập."
          }
          confirmLabel={pending === "delete" ? "Xóa" : pending === "leave" ? "Rời dự án" : "Chuyển quyền"}
          isBusy={busy}
          onConfirm={confirm}
          onCancel={() => setPending(null)}
        />
      )}
    </div>
  );
}
