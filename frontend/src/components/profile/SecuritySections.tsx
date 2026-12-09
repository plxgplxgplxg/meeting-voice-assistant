"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Laptop, LogOut, ShieldAlert, Smartphone } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { TextField } from "@/components/ui/Field";
import { Spinner } from "@/components/ui/Spinner";
import { getErrorMessage } from "@/lib/api";
import {
  deleteAccount,
  getDeletePreview,
  listLoginHistory,
  listSessions,
  revokeOtherSessions,
  revokeSession,
  sendAccountOtp,
} from "@/lib/api/account";
import { OtpCodeField } from "@/components/auth/OtpCodeField";
import { isCompleteOtp } from "@/lib/otp";
import { useAuth } from "@/lib/auth-context";
import { queryKeys } from "@/lib/query-keys";
import type { AuthSession } from "@/types/api";

const METHOD_LABELS: Record<string, string> = { password: "Mật khẩu", google: "Google" };

function formatTime(value: string): string {
  return new Date(value).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
}

function isMobileDevice(session: AuthSession): boolean {
  return session.os === "iOS" || session.os === "Android";
}

function SectionCard({ title, description, children }: { title: string; description?: string; children: React.ReactNode }) {
  return (
    <Card className="p-4 sm:p-6">
      <h2 className="text-base font-medium tracking-tight text-ink sm:text-lg">{title}</h2>
      {description && <p className="mt-1 text-xs text-ink-muted sm:text-sm">{description}</p>}
      <div className="mt-4">{children}</div>
    </Card>
  );
}

/**
 * Devices signed in to the account, with sign-out for one device or for all the others.
 *
 * @returns The sessions card.
 */
export function SessionsCard() {
  const queryClient = useQueryClient();
  const sessions = useQuery({ queryKey: queryKeys.sessions, queryFn: listSessions });
  const [error, setError] = useState<string | null>(null);
  const refresh = () => queryClient.invalidateQueries({ queryKey: queryKeys.sessions });

  const revokeOne = useMutation({
    mutationFn: revokeSession,
    onSuccess: refresh,
    onError: (e: unknown) => setError(getErrorMessage(e, "Không thể đăng xuất thiết bị này.")),
  });
  const revokeOthers = useMutation({
    mutationFn: revokeOtherSessions,
    onSuccess: refresh,
    onError: (e: unknown) => setError(getErrorMessage(e, "Không thể đăng xuất các thiết bị khác.")),
  });
  const others = (sessions.data ?? []).filter((s) => !s.is_current).length;

  return (
    <SectionCard title="Thiết Bị Đăng Nhập" description="Các thiết bị đang đăng nhập vào tài khoản của bạn.">
      {error && <Alert className="mb-3">{error}</Alert>}
      {sessions.isLoading ? (
        <Spinner />
      ) : (
        <ul className="divide-y divide-line">
          {(sessions.data ?? []).map((session) => {
            const Icon = isMobileDevice(session) ? Smartphone : Laptop;
            return (
              <li key={session.id} className="flex items-center gap-3 py-3">
                <Icon aria-hidden="true" className="h-5 w-5 shrink-0 text-ink-muted" />
                <div className="min-w-0 flex-1">
                  <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-ink">
                    <span className="truncate">{session.device_name ?? "Thiết bị không xác định"}</span>
                    {session.is_current && <Badge tone="success">Thiết bị này</Badge>}
                  </p>
                  <p className="truncate text-xs text-ink-muted">
                    {[session.ip_address, METHOD_LABELS[session.login_method], `Hoạt động ${formatTime(session.last_active_at)}`]
                      .filter(Boolean)
                      .join(" · ")}
                  </p>
                </div>
                {!session.is_current && (
                  <Button
                    size="sm"
                    variant="secondary"
                    loading={revokeOne.isPending && revokeOne.variables === session.id}
                    onClick={() => revokeOne.mutate(session.id)}
                  >
                    Đăng xuất
                  </Button>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {others > 0 && (
        <div className="mt-3 flex justify-end">
          <Button variant="danger-outline" size="sm" loading={revokeOthers.isPending} onClick={() => revokeOthers.mutate()}>
            <LogOut aria-hidden="true" className="h-4 w-4" />
            Đăng xuất {others} thiết bị khác
          </Button>
        </div>
      )}
    </SectionCard>
  );
}

/**
 * The latest sign-in attempts of the account, successful and failed.
 *
 * @returns The login history card.
 */
export function LoginHistoryCard() {
  const history = useQuery({ queryKey: queryKeys.loginHistory, queryFn: listLoginHistory });
  return (
    <SectionCard title="Lịch Sử Đăng Nhập" description="Kiểm tra các lần đăng nhập gần đây để phát hiện truy cập lạ.">
      {history.isLoading ? (
        <Spinner />
      ) : (history.data ?? []).length === 0 ? (
        <p className="text-sm text-ink-muted">Chưa có lần đăng nhập nào.</p>
      ) : (
        <ul className="divide-y divide-line">
          {(history.data ?? []).slice(0, 15).map((entry) => (
            <li key={entry.id} className="flex items-center gap-3 py-2.5">
              <Badge tone={entry.status === "success" ? "success" : "danger"}>
                {entry.status === "success" ? "Thành công" : "Thất bại"}
              </Badge>
              <p className="min-w-0 flex-1 truncate text-xs text-ink-soft sm:text-sm">
                {[entry.device_name, entry.ip_address, METHOD_LABELS[entry.method]].filter(Boolean).join(" · ")}
              </p>
              <time className="shrink-0 text-xs text-ink-muted" dateTime={entry.created_at}>
                {formatTime(entry.created_at)}
              </time>
            </li>
          ))}
        </ul>
      )}
    </SectionCard>
  );
}

/**
 * Closes the account after confirming with the password, or the email for a Google-only account.
 *
 * @returns The danger zone card.
 */
export function DeleteAccountCard() {
  const { user, logout } = useAuth();
  const preview = useQuery({ queryKey: queryKeys.deletePreview, queryFn: getDeletePreview });
  const [open, setOpen] = useState(false);
  const [confirmation, setConfirmation] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const needsPassword = preview.data?.has_password ?? true;

  const confirm = async () => {
    setBusy(true);
    setError(null);
    try {
      await deleteAccount(needsPassword ? { password: confirmation, code } : { confirm_email: confirmation, code });
      logout();
    } catch (e: unknown) {
      setError(getErrorMessage(e, "Không thể xóa tài khoản."));
      setBusy(false);
    }
  };

  return (
    <SectionCard title="Xóa Tài Khoản" description="Tài khoản bị đóng và email được giải phóng. Bản ghi bạn tạo không còn truy cập được.">
      {preview.data && !preview.data.can_delete && (
        <Alert tone="warning" className="mb-3">
          Bạn đang sở hữu {preview.data.owned_projects_with_members} dự án chia sẻ với người khác. Hãy chuyển quyền hoặc xóa
          các dự án đó trước.
        </Alert>
      )}
      <Button variant="danger-outline" disabled={!preview.data?.can_delete} onClick={() => setOpen(true)}>
        <ShieldAlert aria-hidden="true" className="h-4 w-4" />
        Xóa tài khoản
      </Button>
      {open && (
        <ConfirmDialog
          title="Xóa tài khoản vĩnh viễn?"
          description={
            <div className="space-y-3">
              <p>Thao tác này không thể hoàn tác. Nhập {needsPassword ? "mật khẩu" : `email ${user?.email ?? ""}`} để xác nhận.</p>
              {error && <Alert>{error}</Alert>}
              <TextField
                label={needsPassword ? "Mật khẩu" : "Email"}
                type={needsPassword ? "password" : "email"}
                value={confirmation}
                onChange={(e) => setConfirmation(e.target.value)}
              />
              <OtpCodeField
                value={code}
                onChange={setCode}
                onSend={() => sendAccountOtp("account_deletion")}
                sentHint={`Mã đã gửi tới ${user?.email ?? "email của bạn"}.`}
              />
            </div>
          }
          confirmLabel="Xóa tài khoản"
          isBusy={busy}
          confirmDisabled={!isCompleteOtp(code) || !confirmation}
          onConfirm={() => void confirm()}
          onCancel={() => {
            setOpen(false);
            setConfirmation("");
            setCode("");
            setError(null);
          }}
        />
      )}
    </SectionCard>
  );
}
