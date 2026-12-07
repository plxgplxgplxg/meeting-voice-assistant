"use client";

import React, { useState, type ReactNode } from "react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { TextAreaField, TextField } from "@/components/ui/Field";
import { getErrorMessage, storeTokens } from "@/lib/api";
import { setPassword } from "@/lib/api/account";
import { changePassword, updateProfile } from "@/lib/api/users";
import { useAuth } from "@/lib/auth-context";
import { useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/query-keys";

interface Feedback {
  type: "success" | "error";
  text: string;
}

function FormCard({ title, feedback, children }: { title: string; feedback: Feedback | null; children: ReactNode }) {
  return (
    <Card className="p-6">
      <h2 className="border-b border-line pb-4 text-lg font-medium tracking-tight text-ink">{title}</h2>
      {feedback && (
        <Alert tone={feedback.type === "success" ? "success" : "danger"} className="mt-4">
          {feedback.text}
        </Alert>
      )}
      <div className="mt-5">{children}</div>
    </Card>
  );
}

/**
 * Card with the account email (read-only), the display name, phone number and a short bio.
 *
 * @returns The profile form.
 */
export function ProfileInfoForm() {
  const { user, refreshUser } = useAuth();
  const [draft, setDraft] = useState<{ name?: string; phone?: string; bio?: string }>({});
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const fullName = draft.name ?? user?.full_name ?? "";
  const phone = draft.phone ?? user?.phone_number ?? "";
  const bio = draft.bio ?? user?.bio ?? "";

  const handleSubmit = async (event: React.FormEvent): Promise<void> => {
    event.preventDefault();
    setFeedback(null);
    setIsSaving(true);
    try {
      await updateProfile({ full_name: fullName, phone_number: phone.trim() || null, bio: bio.trim() || null });
      await refreshUser();
      setDraft({});
      setFeedback({ type: "success", text: "Cập nhật hồ sơ thành công." });
    } catch (error: unknown) {
      setFeedback({ type: "error", text: getErrorMessage(error, "Không thể cập nhật hồ sơ.") });
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <FormCard title="Thông Tin Cá Nhân" feedback={feedback}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField label="Địa Chỉ Email" type="email" disabled value={user?.email || ""} readOnly />
        <TextField
          label="Họ Và Tên"
          type="text"
          required
          minLength={2}
          value={fullName}
          onChange={(e) => setDraft((d) => ({ ...d, name: e.target.value }))}
        />
        <TextField
          label="Số Điện Thoại"
          type="tel"
          autoComplete="tel"
          maxLength={20}
          value={phone}
          onChange={(e) => setDraft((d) => ({ ...d, phone: e.target.value }))}
          placeholder="+84 912 345 678"
        />
        <TextAreaField
          label="Giới Thiệu Ngắn"
          rows={3}
          maxLength={500}
          value={bio}
          onChange={(e) => setDraft((d) => ({ ...d, bio: e.target.value }))}
        />
        <div className="flex justify-end pt-2">
          <Button type="submit" variant="primary" loading={isSaving}>
            {isSaving ? "Đang lưu..." : "Lưu Thay Đổi"}
          </Button>
        </div>
      </form>
    </FormCard>
  );
}

/**
 * Card that changes the account password, or creates one for an account that signed up with Google.
 *
 * Every other device is signed out; this one keeps working with the fresh tokens.
 *
 * @returns The password form.
 */
export function ChangePasswordForm() {
  const { user, refreshUser } = useAuth();
  const queryClient = useQueryClient();
  const hasPassword = user?.has_password ?? true;
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const handleSubmit = async (event: React.FormEvent): Promise<void> => {
    event.preventDefault();
    setFeedback(null);
    setIsSaving(true);
    try {
      const result = hasPassword
        ? await changePassword(currentPassword, newPassword)
        : await setPassword(newPassword);
      storeTokens(result.tokens);
      await refreshUser();
      await queryClient.invalidateQueries({ queryKey: queryKeys.sessions });
      setFeedback({
        type: "success",
        text: hasPassword
          ? "Đổi mật khẩu thành công. Các thiết bị khác đã bị đăng xuất."
          : "Đã tạo mật khẩu. Bạn có thể đăng nhập bằng email và mật khẩu.",
      });
      setCurrentPassword("");
      setNewPassword("");
    } catch (error: unknown) {
      setFeedback({ type: "error", text: getErrorMessage(error, "Không thể đổi mật khẩu.") });
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <FormCard title={hasPassword ? "Đổi Mật Khẩu" : "Tạo Mật Khẩu"} feedback={feedback}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {!hasPassword && (
          <p className="text-sm text-ink-muted">
            Tài khoản này đăng nhập bằng Google. Tạo mật khẩu để có thể đăng nhập bằng email.
          </p>
        )}
        {hasPassword && (
          <TextField
            label="Mật Khẩu Hiện Tại"
            type="password"
            autoComplete="current-password"
            required
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="••••••••"
          />
        )}
        <TextField
          label="Mật Khẩu Mới (Tối thiểu 6 ký tự)"
          type="password"
          autoComplete="new-password"
          required
          minLength={6}
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          placeholder="••••••••"
        />
        <div className="flex justify-end pt-2">
          <Button type="submit" variant="primary" loading={isSaving}>
            {isSaving ? "Đang cập nhật..." : hasPassword ? "Cập Nhật Mật Khẩu" : "Tạo Mật Khẩu"}
          </Button>
        </div>
      </form>
    </FormCard>
  );
}
