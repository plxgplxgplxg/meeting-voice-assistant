"use client";

import React, { useState } from "react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { TextAreaField, TextField } from "@/components/ui/Field";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { useCreateProject } from "@/hooks/useProjects";
import { getErrorMessage } from "@/lib/api";
import type { Project } from "@/types/api";

interface CreateProjectModalProps {
  onCreated: (project: Project) => void;
  onClose: () => void;
}

/**
 * Dialog that creates a project from a name and an optional description.
 *
 * Mounted only while open so the form always starts empty.
 *
 * @param props - Callback with the created project and the close handler.
 * @returns The dialog.
 */
export function CreateProjectModal({ onCreated, onClose }: CreateProjectModalProps) {
  const createProject = useCreateProject();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  const handleSubmit = (event: React.FormEvent): void => {
    event.preventDefault();
    if (!name.trim()) return;
    createProject.mutate(
      { name: name.trim(), description: description.trim() || null },
      { onSuccess: onCreated }
    );
  };

  return (
    <Modal title="Dự Án Mới" onClose={onClose}>
      {createProject.isError && (
        <Alert className="mb-4">{getErrorMessage(createProject.error, "Không thể tạo dự án.")}</Alert>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField
          label="Tên Dự Án"
          type="text"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Ví dụ: Đồ Án Tốt Nghiệp 2024"
        />
        <TextAreaField
          label="Mô Tả"
          rows={2}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Mục tiêu, nhóm làm việc"
        />
        <ModalActions>
          <Button variant="ghost" onClick={onClose}>
            Hủy
          </Button>
          <Button
            type="submit"
            variant="primary"
            loading={createProject.isPending}
            disabled={!name.trim()}
          >
            {createProject.isPending ? "Đang tạo" : "Tạo Dự Án"}
          </Button>
        </ModalActions>
      </form>
    </Modal>
  );
}
