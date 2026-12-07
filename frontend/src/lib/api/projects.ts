import type {
  CreateProjectPayload,
  DeletedProject,
  InviteRole,
  JoinedProject,
  Project,
  ProjectActionItem,
  ProjectActivity,
  ProjectDetail,
  ProjectInvitation,
  ProjectInviteLink,
  ProjectInviteOutcome,
} from "@/types/api";
import { fetchApi } from "./client";

/**
 * List the projects the signed-in user belongs to.
 *
 * @returns Projects.
 */
export function listProjects(): Promise<Project[]> {
  return fetchApi<Project[]>("/projects");
}

/**
 * Fetch a project with its members and meetings.
 *
 * @param projectId - Project identifier.
 * @returns Project detail.
 */
export function getProject(projectId: string): Promise<ProjectDetail> {
  return fetchApi<ProjectDetail>(`/projects/${projectId}`);
}

/**
 * Create a project owned by the signed-in user.
 *
 * @param payload - Project name and optional description.
 * @returns The created project.
 */
export function createProject(payload: CreateProjectPayload): Promise<Project> {
  return fetchApi<Project>("/projects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Attach an existing meeting to a project.
 *
 * @param projectId - Project identifier.
 * @param meetingId - Meeting identifier.
 */
export async function linkMeetingToProject(
  projectId: string,
  meetingId: string
): Promise<void> {
  await fetchApi(`/projects/${projectId}/meetings/${meetingId}`, {
    method: "POST",
  });
}

/**
 * Rename a project or change its description.
 *
 * @param projectId - Project identifier.
 * @param changes - Fields to change.
 * @returns The updated project.
 */
export function updateProject(
  projectId: string,
  changes: Partial<CreateProjectPayload>
): Promise<Project> {
  return fetchApi<Project>(`/projects/${projectId}`, { method: "PATCH", body: JSON.stringify(changes) });
}

/**
 * Move a project to the trash.
 *
 * @param projectId - Project identifier.
 */
export async function deleteProject(projectId: string): Promise<void> {
  await fetchApi(`/projects/${projectId}`, { method: "DELETE" });
}

/** @returns The user's projects in the trash that can still be restored. */
export function listDeletedProjects(): Promise<DeletedProject[]> {
  return fetchApi<DeletedProject[]>("/projects/deleted");
}

/**
 * Bring a trashed project back.
 *
 * @param projectId - Project identifier.
 * @returns The restored project.
 */
export function restoreProject(projectId: string): Promise<Project> {
  return fetchApi<Project>(`/projects/${projectId}/restore`, { method: "POST" });
}

/**
 * Delete a trashed project for good.
 *
 * @param projectId - Project identifier.
 */
export async function purgeProject(projectId: string): Promise<void> {
  await fetchApi(`/projects/${projectId}/permanent`, { method: "DELETE" });
}

/**
 * Copy a project with the meetings the caller can edit.
 *
 * @param projectId - Project identifier.
 * @returns The new project.
 */
export function duplicateProject(projectId: string): Promise<Project> {
  return fetchApi<Project>(`/projects/${projectId}/duplicate`, { method: "POST" });
}

/**
 * Give a project to another member.
 *
 * @param projectId - Project identifier.
 * @param userId - The member who becomes the owner.
 */
export async function transferProject(projectId: string, userId: string): Promise<void> {
  await fetchApi(`/projects/${projectId}/transfer`, { method: "POST", body: JSON.stringify({ user_id: userId }) });
}

/**
 * Leave a project as a member.
 *
 * @param projectId - Project identifier.
 */
export async function leaveProject(projectId: string): Promise<void> {
  await fetchApi(`/projects/${projectId}/leave`, { method: "POST" });
}

/**
 * Change a member's role.
 *
 * @param projectId - Project identifier.
 * @param userId - The member.
 * @param role - New role.
 */
export async function updateMemberRole(projectId: string, userId: string, role: InviteRole): Promise<void> {
  await fetchApi(`/projects/${projectId}/members/${userId}`, { method: "PATCH", body: JSON.stringify({ role }) });
}

/**
 * Remove a member from a project.
 *
 * @param projectId - Project identifier.
 * @param userId - The member.
 */
export async function removeMember(projectId: string, userId: string): Promise<void> {
  await fetchApi(`/projects/${projectId}/members/${userId}`, { method: "DELETE" });
}

/**
 * Invite a person by email: people with an account join at once, others get an email.
 *
 * @param projectId - Project identifier.
 * @param email - Address to invite.
 * @param role - Role to grant.
 * @returns The new member or the pending invitation.
 */
export function inviteByEmail(projectId: string, email: string, role: InviteRole): Promise<ProjectInviteOutcome> {
  return fetchApi<ProjectInviteOutcome>(`/projects/${projectId}/invitations`, {
    method: "POST",
    body: JSON.stringify({ email, role }),
  });
}

/** @returns Pending email invitations of a project. */
export function listInvitations(projectId: string): Promise<ProjectInvitation[]> {
  return fetchApi<ProjectInvitation[]>(`/projects/${projectId}/invitations`);
}

/**
 * Cancel a pending invitation.
 *
 * @param projectId - Project identifier.
 * @param invitationId - Invitation identifier.
 */
export async function revokeInvitation(projectId: string, invitationId: string): Promise<void> {
  await fetchApi(`/projects/${projectId}/invitations/${invitationId}`, { method: "DELETE" });
}

/** @returns The join link settings of a project (owner only). */
export function getInviteLink(projectId: string): Promise<ProjectInviteLink> {
  return fetchApi<ProjectInviteLink>(`/projects/${projectId}/invite-link`);
}

/**
 * Change the join link: switch it on or off, set its role or issue a new token.
 *
 * @param projectId - Project identifier.
 * @param changes - What to change.
 * @returns The new settings.
 */
export function updateInviteLink(
  projectId: string,
  changes: { enabled?: boolean; role?: InviteRole; regenerate?: boolean }
): Promise<ProjectInviteLink> {
  return fetchApi<ProjectInviteLink>(`/projects/${projectId}/invite-link`, {
    method: "PATCH",
    body: JSON.stringify(changes),
  });
}

/**
 * Accept an emailed invitation or use a join link.
 *
 * @param kind - ``invitation`` for the emailed token, ``link`` for a shareable link.
 * @param token - The token from the URL.
 * @returns The joined project.
 */
export function joinProject(kind: "invitation" | "link", token: string): Promise<JoinedProject> {
  return fetchApi<JoinedProject>(kind === "invitation" ? "/projects/join" : "/projects/join-by-link", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

/**
 * Read the activity feed of a project.
 *
 * @param projectId - Project identifier.
 * @returns Entries, newest first.
 */
export function listProjectActivities(projectId: string): Promise<ProjectActivity[]> {
  return fetchApi<ProjectActivity[]>(`/projects/${projectId}/activities?limit=50`);
}

/** @returns Action items of every meeting in the project. */
export function listProjectActionItems(projectId: string): Promise<ProjectActionItem[]> {
  return fetchApi<ProjectActionItem[]>(`/projects/${projectId}/action-items`);
}

/**
 * Remove a meeting from a project; the meeting itself is kept.
 *
 * @param projectId - Project identifier.
 * @param meetingId - Meeting identifier.
 */
export async function unlinkMeeting(projectId: string, meetingId: string): Promise<void> {
  await fetchApi(`/projects/${projectId}/meetings/${meetingId}`, { method: "DELETE" });
}
