"use client";

import React, { use, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, CheckSquare, FileAudio, History, Settings, Users } from "lucide-react";
import { ProjectActionItemsPanel } from "@/components/project/ProjectActionItemsPanel";
import { ProjectActivityPanel } from "@/components/project/ProjectActivityPanel";
import { AddMeetingsModal } from "@/components/project/AddMeetingsModal";
import { ProjectMeetingsPanel } from "@/components/project/ProjectMeetingsPanel";
import { ProjectMembersPanel } from "@/components/project/ProjectMembersPanel";
import { ProjectSettingsPanel } from "@/components/project/ProjectSettingsPanel";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { PageSpinner } from "@/components/ui/Spinner";
import type { Segment } from "@/components/ui/SegmentedControl";
import { TabBar } from "@/components/ui/TabBar";
import { useProjectActions, useProjectDetail, useProjectTabs } from "@/hooks/useProjectWorkspace";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { ROLE_LABELS } from "@/lib/project-roles";
import type { Meeting } from "@/types/api";

type TabKey = "meetings" | "members" | "items" | "activity" | "settings";

const TABS: readonly Segment<TabKey>[] = [
  { key: "meetings", label: "Bản ghi", icon: FileAudio },
  { key: "members", label: "Thành viên", icon: Users },
  { key: "items", label: "Việc cần làm", icon: CheckSquare },
  { key: "activity", label: "Hoạt động", icon: History },
  { key: "settings", label: "Cài đặt", icon: Settings },
];

/**
 * Project workspace: meetings, members and invitations, action items, activity and settings.
 *
 * @param props - Route params; ``id`` is the project id.
 * @returns The project page.
 */
export default function ProjectPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const { user } = useAuth();
  const [tab, setTab] = useState<TabKey>("meetings");
  const [unlinking, setUnlinking] = useState<Meeting | null>(null);
  const [isAdding, setIsAdding] = useState(false);
  const detail = useProjectDetail(id);
  const role = detail.data?.my_role ?? null;
  const isOwner = role === "owner";
  const canEdit = role === "owner" || role === "editor";
  const tabs = useProjectTabs(id, {
    invitations: canEdit && tab === "members",
    link: isOwner && tab === "members",
    activity: tab === "activity",
    items: tab === "items",
  });
  const actions = useProjectActions(id);

  if (detail.isLoading) return <PageSpinner />;
  if (detail.isError || !detail.data || !user) {
    return <Alert>{getErrorMessage(detail.error, "Không thể tải dự án.")}</Alert>;
  }

  const { project, members, meetings } = detail.data;

  return (
    <div className="space-y-5">
      <div className="space-y-3">
        <Link href="/projects" className="inline-flex items-center gap-1.5 text-xs text-ink-muted hover:text-ink sm:text-sm">
          <ArrowLeft aria-hidden="true" className="h-4 w-4" />
          Tất cả dự án
        </Link>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <h1 className="min-w-0 truncate text-xl font-semibold tracking-tight text-ink sm:text-2xl">{project.name}</h1>
          {role && <Badge tone={isOwner ? "info" : "neutral"}>{ROLE_LABELS[role] ?? role}</Badge>}
        </div>
        {project.description && <p className="max-w-2xl text-sm text-ink-muted">{project.description}</p>}
      </div>

      <TabBar items={TABS} value={tab} onChange={setTab} label="Mục của dự án" className="border-b border-line" />

      {tab === "meetings" && <ProjectMeetingsPanel meetings={meetings} canEdit={canEdit} onUnlink={setUnlinking} onAdd={() => setIsAdding(true)} />}
      {tab === "members" && (
        <ProjectMembersPanel members={members} myUserId={user.id} isOwner={isOwner} canInvite={canEdit} tabs={tabs} actions={actions} />
      )}
      {tab === "items" && (
        <ProjectActionItemsPanel items={tabs.actionItems.data} isLoading={tabs.actionItems.isLoading} error={tabs.actionItems.error} />
      )}
      {tab === "activity" && (
        <ProjectActivityPanel activities={tabs.activities.data} isLoading={tabs.activities.isLoading} error={tabs.activities.error} />
      )}
      {tab === "settings" && (
        <ProjectSettingsPanel
          project={project}
          members={members}
          isOwner={isOwner}
          canEdit={canEdit}
          actions={actions}
          onDuplicated={(copyId) => router.push(`/projects/${copyId}`)}
          onGone={() => router.replace("/projects")}
        />
      )}

      {isAdding && (
        <AddMeetingsModal
          projectId={id}
          linkedMeetingIds={meetings.map((meeting) => meeting.id)}
          onClose={() => setIsAdding(false)}
        />
      )}

      {unlinking && (
        <ConfirmDialog
          title="Gỡ bản ghi khỏi dự án?"
          description={`"${unlinking.title}" vẫn được giữ trong tài khoản của chủ bản ghi, chỉ không còn thuộc dự án này.`}
          confirmLabel="Gỡ"
          isBusy={actions.unlinkMeeting.isPending}
          onConfirm={() => actions.unlinkMeeting.mutate(unlinking.id, { onSettled: () => setUnlinking(null) })}
          onCancel={() => setUnlinking(null)}
        />
      )}
    </div>
  );
}
