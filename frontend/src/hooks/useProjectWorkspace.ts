"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  deleteProject,
  duplicateProject,
  getInviteLink,
  getProject,
  inviteByEmail,
  leaveProject,
  linkMeetingToProject,
  listDeletedProjects,
  listInvitations,
  listProjectActionItems,
  listProjectActivities,
  purgeProject,
  removeMember,
  restoreProject,
  revokeInvitation,
  transferProject,
  unlinkMeeting,
  updateInviteLink,
  updateMemberRole,
  updateProject,
} from "@/lib/api/projects";
import { useAuth } from "@/lib/auth-context";
import { queryKeys } from "@/lib/query-keys";
import type { InviteRole } from "@/types/api";

/**
 * Load a project with its members and meetings.
 *
 * @param projectId - Project identifier.
 * @returns The detail query.
 */
export function useProjectDetail(projectId: string) {
  return useQuery({ queryKey: queryKeys.projectDetail(projectId), queryFn: () => getProject(projectId) });
}

/**
 * Load one of the lazily shown project tabs.
 *
 * @param projectId - Project identifier.
 * @param enabled - Whether the tab is open and the caller may read it.
 * @returns Queries for invitations, the join link, the activity feed and the action items.
 */
export function useProjectTabs(projectId: string, enabled: { invitations: boolean; link: boolean; activity: boolean; items: boolean }) {
  return {
    invitations: useQuery({
      queryKey: queryKeys.projectInvitations(projectId),
      queryFn: () => listInvitations(projectId),
      enabled: enabled.invitations,
    }),
    inviteLink: useQuery({
      queryKey: queryKeys.projectInviteLink(projectId),
      queryFn: () => getInviteLink(projectId),
      enabled: enabled.link,
    }),
    activities: useQuery({
      queryKey: queryKeys.projectActivities(projectId),
      queryFn: () => listProjectActivities(projectId),
      enabled: enabled.activity,
    }),
    actionItems: useQuery({
      queryKey: queryKeys.projectActionItems(projectId),
      queryFn: () => listProjectActionItems(projectId),
      enabled: enabled.items,
    }),
  };
}

/**
 * Mutations on one project. Each refreshes everything cached for the project and the project list.
 *
 * @param projectId - Project identifier.
 * @returns The mutation hooks, one per action.
 */
export function useProjectActions(projectId: string) {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const refresh = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["project", projectId] }),
      queryClient.invalidateQueries({ queryKey: queryKeys.projects(user?.id ?? null) }),
    ]);
  };
  const options = { onSuccess: refresh };

  return {
    update: useMutation({ mutationFn: (changes: { name?: string; description?: string | null }) => updateProject(projectId, changes), ...options }),
    remove: useMutation({ mutationFn: () => deleteProject(projectId), ...options }),
    duplicate: useMutation({ mutationFn: () => duplicateProject(projectId), ...options }),
    transfer: useMutation({ mutationFn: (userId: string) => transferProject(projectId, userId), ...options }),
    leave: useMutation({ mutationFn: () => leaveProject(projectId), ...options }),
    changeRole: useMutation({ mutationFn: (v: { userId: string; role: InviteRole }) => updateMemberRole(projectId, v.userId, v.role), ...options }),
    removeMember: useMutation({ mutationFn: (userId: string) => removeMember(projectId, userId), ...options }),
    invite: useMutation({ mutationFn: (v: { email: string; role: InviteRole }) => inviteByEmail(projectId, v.email, v.role), ...options }),
    revokeInvitation: useMutation({ mutationFn: (id: string) => revokeInvitation(projectId, id), ...options }),
    updateLink: useMutation({
      mutationFn: (changes: { enabled?: boolean; role?: InviteRole; regenerate?: boolean }) => updateInviteLink(projectId, changes),
      ...options,
    }),
    unlinkMeeting: useMutation({ mutationFn: (meetingId: string) => unlinkMeeting(projectId, meetingId), ...options }),
  };
}

/**
 * The trash of the signed-in user, with restore and permanent delete.
 *
 * @returns The trashed projects query and its two mutations.
 */
export function useProjectTrash() {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const refresh = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: queryKeys.deletedProjects }),
      queryClient.invalidateQueries({ queryKey: queryKeys.projects(user?.id ?? null) }),
    ]);
  };
  return {
    trash: useQuery({ queryKey: queryKeys.deletedProjects, queryFn: listDeletedProjects }),
    restore: useMutation({ mutationFn: restoreProject, onSuccess: refresh }),
    purge: useMutation({ mutationFn: purgeProject, onSuccess: refresh }),
  };
}

/**
 * Attach existing meetings to a project and refresh everything that lists them.
 *
 * @returns Mutation taking ``{ projectId, meetingIds }`` and resolving to the number linked.
 */
export function useLinkMeetings() {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  return useMutation({
    mutationFn: async ({ projectId, meetingIds }: { projectId: string; meetingIds: readonly string[] }) => {
      for (const meetingId of meetingIds) await linkMeetingToProject(projectId, meetingId);
      return meetingIds.length;
    },
    onSuccess: async (_count, { projectId }) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.projectDetail(projectId) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.projects(user?.id ?? null) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.meetings }),
      ]);
    },
  });
}
