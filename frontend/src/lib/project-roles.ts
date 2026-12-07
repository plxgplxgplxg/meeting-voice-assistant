import type { InviteRole } from "@/types/api";

export const ROLE_LABELS: Record<string, string> = {
  owner: "Chủ sở hữu",
  editor: "Biên tập viên",
  viewer: "Người xem",
};

export const INVITE_ROLES: readonly InviteRole[] = ["editor", "viewer"];

const ACTIVITY_TEXT: Record<string, (payload: Record<string, unknown>) => string> = {
  project_created: () => "đã tạo dự án",
  project_updated: () => "đã cập nhật thông tin dự án",
  project_deleted: () => "đã chuyển dự án vào thùng rác",
  project_restored: () => "đã khôi phục dự án",
  member_added: (p) => `đã thêm ${String(p.name ?? "một thành viên")} (${ROLE_LABELS[String(p.role)] ?? String(p.role)})`,
  member_joined: (p) => `${String(p.name ?? "Một thành viên")} đã tham gia dự án`,
  member_left: () => "đã rời dự án",
  member_removed: () => "đã xóa một thành viên",
  member_role_changed: (p) => `đã đổi quyền một thành viên thành ${ROLE_LABELS[String(p.role)] ?? String(p.role)}`,
  invitation_sent: (p) => `đã mời ${String(p.email ?? "một email")}`,
  invite_link_updated: (p) => (p.enabled ? "đã bật liên kết mời" : "đã tắt liên kết mời"),
  ownership_transferred: () => "đã chuyển quyền sở hữu dự án",
  meeting_added: () => "đã thêm một bản ghi",
  meeting_removed: () => "đã gỡ một bản ghi",
};

/**
 * Describe a project activity entry in Vietnamese.
 *
 * @param action - Event name from the backend.
 * @param payload - Facts stored with the event.
 * @returns A short phrase that follows the actor's name.
 */
export function describeActivity(action: string, payload: Record<string, unknown>): string {
  return (ACTIVITY_TEXT[action] ?? (() => "đã thực hiện một thay đổi"))(payload);
}

/**
 * Build the join link a project owner shares.
 *
 * @param origin - Site origin, such as ``https://app.example.com``.
 * @param token - Invite link token.
 * @returns The absolute URL of the join page.
 */
export function buildInviteUrl(origin: string, token: string): string {
  return `${origin}/projects/join?link=${encodeURIComponent(token)}`;
}
