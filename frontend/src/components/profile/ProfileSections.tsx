"use client";

import React, { useState, type ReactNode } from "react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { TextField } from "@/components/ui/Field";
import { getErrorMessage, storeTokens } from "@/lib/api";
import { changePassword, updateProfile } from "@/lib/api/users";
import { useAuth } from "@/lib/auth-context";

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
 * Card with the account email (read-only) and an editable full name.
 *
 * @returns The profile form.
 */
export function ProfileInfoForm() {
  const { user, refreshUser } = useAuth();
  const [draftName, setDraftName] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const fullName = draftName ?? user?.full_name ?? "";

  const handleSubmit = async (event: React.FormEvent): Promise<void> => {
    event.preventDefault();
    setFeedback(null);
    setIsSaving(true);
    try {
      await updateProfile(fullName);
      await refreshUser();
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
          value={fullName}
          onChange={(e) => setDraftName(e.target.value)}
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
 * Card that changes the account password and keeps the current session signed in.
 *
 * @returns The password form.
 */
export function ChangePasswordForm() {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const handleSubmit = async (event: React.FormEvent): Promise<void> => {
    event.preventDefault();
    setFeedback(null);
    setIsSaving(true);
    try {
      const result = await changePassword(currentPassword, newPassword);
      storeTokens(result.tokens);
      setFeedback({ type: "success", text: "Đổi mật khẩu thành công." });
      setCurrentPassword("");
      setNewPassword("");
    } catch (error: unknown) {
      setFeedback({ type: "error", text: getErrorMessage(error, "Mật khẩu hiện tại không chính xác.") });
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <FormCard title="Đổi Mật Khẩu" feedback={feedback}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField
          label="Mật Khẩu Hiện Tại"
          type="password"
          required
          value={currentPassword}
          onChange={(e) => setCurrentPassword(e.target.value)}
          placeholder="••••••••"
        />
        <TextField
          label="Mật Khẩu Mới (Tối thiểu 6 ký tự)"
          type="password"
          required
          minLength={6}
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          placeholder="••••••••"
        />
        <div className="flex justify-end pt-2">
          <Button type="submit" variant="primary" loading={isSaving}>
            {isSaving ? "Đang cập nhật..." : "Cập Nhật Mật Khẩu"}
          </Button>
        </div>
      </form>
    </FormCard>
  );
}
