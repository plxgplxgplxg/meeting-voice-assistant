"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FileAudio, FolderKanban, Plus, Users } from "lucide-react";
import { CreateProjectModal } from "@/components/project/CreateProjectModal";
import { LibraryTabs } from "@/components/trash/LibraryTabs";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { PageSpinner } from "@/components/ui/Spinner";
import { useProjects } from "@/hooks/useProjects";
import { getErrorMessage } from "@/lib/api";
import { ROLE_LABELS } from "@/lib/project-roles";

/**
 * List of the projects the user owns or belongs to.
 *
 * @returns The projects page.
 */
export default function ProjectsPage() {
  const router = useRouter();
  const projects = useProjects();
  const [isCreateOpen, setIsCreateOpen] = useState(false);

  const createButton = (
    <Button variant="primary" onClick={() => setIsCreateOpen(true)}>
      <Plus aria-hidden="true" className="h-4 w-4" />
      <span>Tạo dự án</span>
    </Button>
  );

  const renderBody = (): React.ReactNode => {
    if (projects.isLoading) return <PageSpinner />;
    if (projects.isError) return <Alert>{getErrorMessage(projects.error, "Không thể tải danh sách dự án.")}</Alert>;
    const items = projects.data ?? [];
    if (items.length === 0) return <EmptyState icon={FolderKanban} title="Chưa có dự án" action={createButton} />;

    return (
      <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {items.map((project) => (
          <li key={project.id}>
            <Link href={`/projects/${project.id}`} className="block h-full">
              <Card className="flex h-full flex-col gap-3 p-4 transition-shadow hover:shadow-md sm:p-5">
                <div className="flex items-start justify-between gap-2">
                  <h2 className="min-w-0 truncate text-sm font-medium text-ink sm:text-base">{project.name}</h2>
                  {project.my_role && (
                    <Badge tone={project.my_role === "owner" ? "info" : "neutral"}>{ROLE_LABELS[project.my_role] ?? project.my_role}</Badge>
                  )}
                </div>
                <p className="line-clamp-2 min-h-[2.5rem] text-xs text-ink-muted sm:text-sm">{project.description || "Chưa có mô tả"}</p>
                <div className="mt-auto flex items-center gap-4 text-xs text-ink-muted">
                  <span className="flex items-center gap-1.5">
                    <FileAudio aria-hidden="true" className="h-3.5 w-3.5" />
                    {project.meetings_count} bản ghi
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Users aria-hidden="true" className="h-3.5 w-3.5" />
                    {project.members_count} thành viên
                  </span>
                </div>
              </Card>
            </Link>
          </li>
        ))}
      </ul>
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Dự Án" actions={createButton} />
      <LibraryTabs active="projects" />
      {renderBody()}
      {isCreateOpen && (
        <CreateProjectModal
          onClose={() => setIsCreateOpen(false)}
          onCreated={(project) => {
            setIsCreateOpen(false);
            router.push(`/projects/${project.id}`);
          }}
        />
      )}
    </div>
  );
}
