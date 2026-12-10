type ShareScope = string | null;

const meetingScope = (meetingId: string, shareToken: ShareScope) =>
  ["meeting", meetingId, shareToken] as const;

/**
 * Central factory for React Query keys.
 *
 * Meeting keys carry the share token so data fetched as a guest is never reused
 * for the signed-in view of the same meeting.
 */
export const queryKeys = {
  meetingList: (userId: string | null, projectId: string | null) =>
    ["meetings", userId, projectId] as const,
  meetings: ["meetings"] as const,
  meeting: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "detail"] as const,
  transcript: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "transcript"] as const,
  summary: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "summary"] as const,
  actionItems: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "action-items"] as const,
  chat: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "chat"] as const,
  agentActions: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "agent-actions"] as const,
  changeSets: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "change-sets"] as const,
  artifacts: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "artifacts"] as const,
  audioUrl: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "audio-url"] as const,
  exportFormats: (meetingId: string, shareToken: ShareScope) =>
    [...meetingScope(meetingId, shareToken), "export-formats"] as const,
  liveSessions: ["live-sessions"] as const,
  conversationsAll: ["conversations"] as const,
  conversations: (scope: string, meetingId: string | null) => ["conversations", scope, meetingId] as const,
  conversation: (conversationId: string) => ["conversations", "detail", conversationId] as const,
  conversationMessages: (conversationId: string) => ["conversation", conversationId, "messages"] as const,
  projects: (userId: string | null) => ["projects", userId] as const,
  projectDetail: (projectId: string) => ["project", projectId, "detail"] as const,
  projectInvitations: (projectId: string) => ["project", projectId, "invitations"] as const,
  projectInviteLink: (projectId: string) => ["project", projectId, "invite-link"] as const,
  projectActivities: (projectId: string) => ["project", projectId, "activities"] as const,
  projectActionItems: (projectId: string) => ["project", projectId, "action-items"] as const,
  deletedMeetings: ["meetings", "deleted"] as const,
  deletedProjects: ["projects", "deleted"] as const,
  sessions: ["auth", "sessions"] as const,
  loginHistory: ["auth", "login-history"] as const,
  deletePreview: ["auth", "delete-preview"] as const,
  plans: ["plans"] as const,
  subscriptions: ["subscription"] as const,
  subscription: (userId: string | null) => ["subscription", userId] as const,
  order: (orderCode: string) => ["order", orderCode] as const,
};
