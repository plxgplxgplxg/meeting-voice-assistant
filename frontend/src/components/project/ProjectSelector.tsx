"use client";

import React, { useRef, useState } from "react";
import { Check, ChevronDown, Folder, Plus } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { MenuItem, PopoverPanel } from "@/components/ui/Popover";
import { useDismiss } from "@/hooks/useDismiss";
import { useProjects } from "@/hooks/useProjects";
import { useAuth } from "@/lib/auth-context";
import type { Project } from "@/types/api";
import { CreateProjectModal } from "./CreateProjectModal";

interface ProjectSelectorProps {
  selectedProjectId: string | null;
  onSelectProject: (projectId: string | null, project: Project | null) => void;
}

const ALL_MEETINGS_LABEL = "Tất Cả Cuộc Họp";

/**
 * Dropdown that scopes the dashboard to one project, with a shortcut to create a project.
 *
 * @param props - The selected project id and the selection callback.
 * @returns The selector, or null for guests.
 */
export function ProjectSelector({ selectedProjectId, onSelectProject }: ProjectSelectorProps) {
  const { user } = useAuth();
  const projectsQuery = useProjects();
  const [isOpen, setIsOpen] = useState(false);
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useDismiss(containerRef, isOpen, () => setIsOpen(false));

  if (!user) return null;

  const projects = projectsQuery.data ?? [];
  const selectedProject = projects.find((project) => project.id === selectedProjectId) ?? null;

  const choose = (project: Project | null): void => {
    onSelectProject(project?.id ?? null, project);
    setIsOpen(false);
  };

  return (
    <>
      <div className="relative" ref={containerRef}>
        <Button
          onClick={() => setIsOpen((open) => !open)}
          aria-haspopup="menu"
          aria-expanded={isOpen}
        >
          <Folder aria-hidden="true" className="h-4 w-4 text-ink-muted" />
          <span className="max-w-[140px] truncate">
            {selectedProject ? selectedProject.name : ALL_MEETINGS_LABEL}
          </span>
          <ChevronDown aria-hidden="true" className="h-4 w-4 text-ink-muted" />
        </Button>

        {isOpen && (
          <PopoverPanel className="left-0 w-64">
            <MenuItem selected={selectedProjectId === null} onClick={() => choose(null)}>
              <span>{ALL_MEETINGS_LABEL}</span>
              {selectedProjectId === null && <Check aria-hidden="true" className="h-4 w-4" />}
            </MenuItem>

            {projects.length > 0 && <div className="my-1 border-t border-line" />}

            <div className="max-h-48 overflow-y-auto">
              {projects.map((project) => (
                <MenuItem
                  key={project.id}
                  selected={selectedProjectId === project.id}
                  onClick={() => choose(project)}
                >
                  <span className="truncate">{project.name}</span>
                  {selectedProjectId === project.id && <Check aria-hidden="true" className="h-4 w-4 shrink-0" />}
                </MenuItem>
              ))}
            </div>

            <div className="my-1 border-t border-line" />

            <MenuItem
              className="justify-start font-medium text-ink"
              onClick={() => {
                setIsOpen(false);
                setIsCreateOpen(true);
              }}
            >
              <Plus aria-hidden="true" className="h-4 w-4" />
              <span>Tạo Dự Án Mới</span>
            </MenuItem>
          </PopoverPanel>
        )}
      </div>

      {isCreateOpen && (
        <CreateProjectModal
          onCreated={(project) => {
            onSelectProject(project.id, project);
            setIsCreateOpen(false);
          }}
          onClose={() => setIsCreateOpen(false)}
        />
      )}
    </>
  );
}
