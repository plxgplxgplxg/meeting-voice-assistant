"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Lock, Mail, User as UserIcon } from "lucide-react";
import { AuthFormShell } from "@/components/auth/AuthFormShell";
import { GoogleSignInButton } from "@/components/auth/GoogleSignInButton";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { safeNextPath } from "@/lib/auth-redirect";

export default function RegisterPage() {
  const router = useRouter();
  const next = useSearchParams().get("next");
  const { register } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await register(email, fullName, password);
      router.push(safeNextPath(next));
    } catch (error: unknown) {
      setError(getErrorMessage(error, "Không thể tạo tài khoản."));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthFormShell
      title="Đăng Ký Tài Khoản"
      subtitle="Bắt đầu với gói miễn phí. Chúng tôi sẽ gửi mã xác thực tới email của bạn."
      error={error}
      footer={
        <>
          Đã có tài khoản?{" "}
          <Link
            href={next ? `/login?next=${encodeURIComponent(next)}` : "/login"}
            className="font-medium text-ink underline underline-offset-4 hover:text-ink-soft"
          >
            Đăng nhập ngay
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField
          label="Họ Và Tên"
          type="text"
          autoComplete="name"
          required
          leadingIcon={UserIcon}
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          placeholder="Nguyễn Văn A"
        />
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
          label="Mật Khẩu (Tối thiểu 6 ký tự)"
          type="password"
          autoComplete="new-password"
          required
          minLength={6}
          leadingIcon={Lock}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="••••••••"
        />
        <Button type="submit" variant="primary" size="lg" disabled={isSubmitting} className="mt-2 w-full">
          {isSubmitting ? "Đang khởi tạo..." : "Tạo Tài Khoản"}
        </Button>
      </form>
      <GoogleSignInButton next={next} onError={setError} />
    </AuthFormShell>
  );
}
