"use client";

import React, { useState } from "react";
import { Check, Copy, Link2, Mail, RefreshCw, Trash2, UserPlus } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Field";
import { Spinner } from "@/components/ui/Spinner";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import type { useProjectActions, useProjectTabs } from "@/hooks/useProjectWorkspace";
import { getErrorMessage } from "@/lib/api";
import { INVITE_ROLES, ROLE_LABELS, buildInviteUrl } from "@/lib/project-roles";
import type { InviteRole, ProjectMember } from "@/types/api";

interface ProjectMembersPanelProps {
  members: ProjectMember[];
  myUserId: string;
  isOwner: boolean;
  canInvite: boolean;
  tabs: ReturnType<typeof useProjectTabs>;
  actions: ReturnType<typeof useProjectActions>;
}

function RoleSelect({ value, onChange, disabled }: { value: InviteRole; onChange: (role: InviteRole) => void; disabled?: boolean }) {
  return (
    <select
      aria-label="Quyền"
      value={value}
      disabled={disabled}
      onChange={(event) => onChange(event.target.value as InviteRole)}
      className="h-8 rounded-lg border border-line bg-white px-2 text-xs text-ink outline-none focus:border-ink/40 sm:text-sm"
    >
      {INVITE_ROLES.map((role) => (
        <option key={role} value={role}>
          {ROLE_LABELS[role]}
        </option>
      ))}
    </select>
  );
}

function InviteForm({ actions }: { actions: ProjectMembersPanelProps["actions"] }) {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<InviteRole>("viewer");
  const [message, setMessage] = useState<{ tone: "success" | "danger"; text: string } | null>(null);

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    setMessage(null);
    actions.invite.mutate(
      { email: email.trim(), role },
      {
        onSuccess: (outcome) => {
          setMessage({
            tone: "success",
            text: outcome.added_member
              ? `Đã thêm ${outcome.added_member.full_name} vào dự án.`
              : `Đã gửi email mời tới ${email.trim()}. Lời mời có hiệu lực 7 ngày.`,
          });
          setEmail("");
        },
        onError: (error: unknown) => setMessage({ tone: "danger", text: getErrorMessage(error, "Không thể gửi lời mời.") }),
      }
    );
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row">
        <Input
          type="email"
          required
          leadingIcon={Mail}
          placeholder="email@congty.com"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          aria-label="Email người được mời"
        />
        <div className="flex items-center gap-2">
          <RoleSelect value={role} onChange={setRole} />
          <Button type="submit" variant="primary" size="md" loading={actions.invite.isPending}>
            <UserPlus aria-hidden="true" className="h-4 w-4" />
            Mời
          </Button>
        </div>
      </div>
      {message && <Alert tone={message.tone}>{message.text}</Alert>}
    </form>
  );
}

function InviteLinkCard({ tabs, actions }: Pick<ProjectMembersPanelProps, "tabs" | "actions">) {
  const { copiedKey, copy } = useCopyToClipboard<"link">();
  const copied = copiedKey === "link";
  const link = tabs.inviteLink.data;
  const url = link?.token ? buildInviteUrl(window.location.origin, link.token) : "";

  return (
    <Card className="space-y-3 p-4">
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <h3 className="flex items-center gap-2 text-sm font-medium text-ink">
            <Link2 aria-hidden="true" className="h-4 w-4" />
            Liên kết mời
          </h3>
          <p className="text-xs text-ink-muted">Ai có liên kết và đăng nhập đều có thể tham gia với quyền được chọn.</p>
        </div>
        <label className="flex shrink-0 items-center gap-2 text-xs text-ink-soft sm:text-sm">
          <input
            type="checkbox"
            checked={link?.enabled ?? false}
            disabled={!link || actions.updateLink.isPending}
            onChange={(event) => actions.updateLink.mutate({ enabled: event.target.checked })}
          />
          Bật
        </label>
      </div>
      {link?.enabled && (
        <div className="space-y-2">
          <div className="flex gap-2">
            <Input readOnly value={url} aria-label="Liên kết mời" onFocus={(event) => event.currentTarget.select()} />
            <Button variant="secondary" onClick={() => void copy("link", url)} aria-label="Sao chép liên kết">
              {copied ? <Check aria-hidden="true" className="h-4 w-4" /> : <Copy aria-hidden="true" className="h-4 w-4" />}
            </Button>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <RoleSelect value={link.role} onChange={(role) => actions.updateLink.mutate({ role })} disabled={actions.updateLink.isPending} />
            <Button variant="ghost" size="sm" onClick={() => actions.updateLink.mutate({ regenerate: true })}>
              <RefreshCw aria-hidden="true" className="h-3.5 w-3.5" />
              Tạo liên kết mới
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}

/**
 * Members of a project, with role changes, removal, email invitations and the join link.
 *
 * @param props - Members, the viewer's rights and the shared queries and mutations.
 * @returns The members tab.
 */
export function ProjectMembersPanel({ members, myUserId, isOwner, canInvite, tabs, actions }: ProjectMembersPanelProps) {
  return (
    <div className="space-y-4">
      {canInvite && (
        <Card className="space-y-3 p-4">
          <h3 className="text-sm font-medium text-ink">Mời thành viên</h3>
          <InviteForm actions={actions} />
        </Card>
      )}
      {isOwner && <InviteLinkCard tabs={tabs} actions={actions} />}

      <Card padded={false} className="divide-y divide-line">
        {members.map((member) => (
          <div key={member.id} className="flex items-center gap-3 px-4 py-3">
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-ink">
                {member.full_name}
                {member.user_id === myUserId && <span className="ml-1.5 text-xs font-normal text-ink-muted">(bạn)</span>}
              </p>
              <p className="truncate text-xs text-ink-muted">{member.email}</p>
            </div>
            {member.role === "owner" || !isOwner ? (
              <Badge tone={member.role === "owner" ? "info" : "neutral"}>{ROLE_LABELS[member.role] ?? member.role}</Badge>
            ) : (
              <RoleSelect
                value={member.role as InviteRole}
                onChange={(role) => actions.changeRole.mutate({ userId: member.user_id, role })}
                disabled={actions.changeRole.isPending}
              />
            )}
            {isOwner && member.role !== "owner" && (
              <Button
                variant="ghost"
                size="icon-sm"
                aria-label={`Xóa ${member.full_name} khỏi dự án`}
                onClick={() => actions.removeMember.mutate(member.user_id)}
              >
                <Trash2 aria-hidden="true" className="h-4 w-4" />
              </Button>
            )}
          </div>
        ))}
      </Card>

      {canInvite && (
        <div>
          <h3 className="mb-2 text-sm font-medium text-ink">Lời mời đang chờ</h3>
          {tabs.invitations.isLoading ? (
            <Spinner />
          ) : (tabs.invitations.data ?? []).length === 0 ? (
            <p className="text-xs text-ink-muted sm:text-sm">Không có lời mời nào đang chờ.</p>
          ) : (
            <Card padded={false} className="divide-y divide-line">
              {(tabs.invitations.data ?? []).map((invitation) => (
                <div key={invitation.id} className="flex items-center gap-3 px-4 py-2.5">
                  <p className="min-w-0 flex-1 truncate text-sm text-ink">{invitation.email}</p>
                  <Badge>{ROLE_LABELS[invitation.role] ?? invitation.role}</Badge>
                  <Button variant="ghost" size="sm" onClick={() => actions.revokeInvitation.mutate(invitation.id)}>
                    Thu hồi
                  </Button>
                </div>
              ))}
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
