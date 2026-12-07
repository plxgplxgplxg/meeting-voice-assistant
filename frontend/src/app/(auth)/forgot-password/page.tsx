"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { KeyRound, Lock, Mail } from "lucide-react";
import { AuthFormShell } from "@/components/auth/AuthFormShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { getErrorMessage } from "@/lib/api";
import { requestPasswordReset, resetPassword } from "@/lib/api/account";

type Step = "email" | "code";

/**
 * Two-step password reset: enter the email, then the emailed code and a new password.
 *
 * @returns The reset form.
 */
export default function ForgotPasswordPage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async (action: () => Promise<void>, fallback: string) => {
    setError(null);
    setBusy(true);
    try {
      await action();
    } catch (e: unknown) {
      setError(getErrorMessage(e, fallback));
    } finally {
      setBusy(false);
    }
  };

  const sendCode = (event: React.FormEvent) => {
    event.preventDefault();
    void run(async () => {
      await requestPasswordReset(email);
      setNotice("Nếu email đã đăng ký, mã xác nhận 6 số đã được gửi. Mã có hiệu lực 10 phút.");
      setStep("code");
    }, "Không thể gửi mã xác nhận.");
  };

  const reset = (event: React.FormEvent) => {
    event.preventDefault();
    void run(async () => {
      await resetPassword(email, code, password);
      router.push("/login");
    }, "Không thể đặt lại mật khẩu.");
  };

  return (
    <AuthFormShell
      title="Quên Mật Khẩu"
      subtitle={step === "email" ? "Nhập email để nhận mã xác nhận" : "Nhập mã trong email và mật khẩu mới"}
      error={error}
      footer={
        <Link href="/login" className="font-medium text-ink underline underline-offset-4 hover:text-ink-soft">
          Quay lại đăng nhập
        </Link>
      }
    >
      {notice && step === "code" && (
        <Alert tone="info" className="mb-4">
          {notice}
        </Alert>
      )}
      {step === "email" ? (
        <form onSubmit={sendCode} className="space-y-4">
          <TextField label="Địa Chỉ Email" type="email" autoComplete="email" required leadingIcon={Mail} value={email} onChange={(e) => setEmail(e.target.value)} />
          <Button type="submit" variant="primary" size="lg" loading={busy} className="w-full">
            Gửi mã xác nhận
          </Button>
        </form>
      ) : (
        <form onSubmit={reset} className="space-y-4">
          <TextField
            label="Mã xác nhận (6 số)"
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="\d{6}"
            maxLength={6}
            required
            leadingIcon={KeyRound}
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
          />
          <TextField
            label="Mật Khẩu Mới (Tối thiểu 6 ký tự)"
            type="password"
            autoComplete="new-password"
            minLength={6}
            required
            leadingIcon={Lock}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <Button type="submit" variant="primary" size="lg" loading={busy} className="w-full">
            Đặt lại mật khẩu
          </Button>
          <button type="button" className="w-full text-center text-xs text-ink-muted underline underline-offset-4" onClick={() => setStep("email")}>
            Gửi lại mã
          </button>
        </form>
      )}
    </AuthFormShell>
  );
}
