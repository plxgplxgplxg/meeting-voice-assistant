"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Lock, Mail } from "lucide-react";
import { AuthFormShell } from "@/components/auth/AuthFormShell";
import { GoogleSignInButton } from "@/components/auth/GoogleSignInButton";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { safeNextPath } from "@/lib/auth-redirect";

export default function LoginPage() {
  const router = useRouter();
  const next = useSearchParams().get("next");
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await login(email, password);
      router.push(safeNextPath(next));
    } catch (error: unknown) {
      setError(getErrorMessage(error, "Email hoặc mật khẩu không chính xác."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthFormShell
      title="Đăng Nhập"
      subtitle="Đăng nhập để tiếp tục với các bản ghi của bạn"
      error={error}
      footer={
        <>
          Chưa có tài khoản?{" "}
          <Link
            href={next ? `/register?next=${encodeURIComponent(next)}` : "/register"}
            className="font-medium text-ink underline underline-offset-4 hover:text-ink-soft"
          >
            Đăng ký tài khoản mới
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField
          label="Địa Chỉ Email"
          type="email"
          autoComplete="email"
          required
          leadingIcon={Mail}
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="ten@congty.com"
        />
        <TextField
          label="Mật Khẩu"
          type="password"
          autoComplete="current-password"
          required
          leadingIcon={Lock}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="••••••••"
        />
        <div className="-mt-1 text-right">
          <Link href="/forgot-password" className="text-xs text-ink-muted underline underline-offset-4 hover:text-ink">
            Quên mật khẩu?
          </Link>
        </div>
        <Button type="submit" variant="primary" size="lg" disabled={isSubmitting} className="mt-2 w-full">
          {isSubmitting ? "Đang xác thực..." : "Đăng Nhập"}
        </Button>
      </form>
      <GoogleSignInButton next={next} onError={setError} />
    </AuthFormShell>
  );
}
