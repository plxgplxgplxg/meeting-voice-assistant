"use client";

import React, { useState } from "react";
import { MailWarning } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { getErrorMessage } from "@/lib/api";
import { sendEmailVerification, verifyEmail } from "@/lib/api/account";
import { useAuth } from "@/lib/auth-context";
import { isCompleteOtp } from "@/lib/otp";
import { OtpCodeField } from "./OtpCodeField";

/**
 * Banner shown to signed-in users whose email is not verified, opening a dialog to enter the code.
 *
 * Unverified accounts cannot upload recordings, pay or invite others, so the banner explains why and how to fix it.
 *
 * @returns The banner, or nothing for verified accounts.
 */
export function VerifyEmailBanner() {
  const { user, refreshUser } = useAuth();
  const [open, setOpen] = useState(false);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!user || user.email_verified) return null;

  const submit = async (event: React.FormEvent): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await verifyEmail(code);
      await refreshUser();
      setOpen(false);
      setCode("");
    } catch (cause: unknown) {
      setError(getErrorMessage(cause, "Không thể xác thực email."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div
        role="status"
        className="flex flex-wrap items-center gap-3 border-b border-warning-line bg-warning-soft px-4 py-2 text-sm text-warning-ink"
      >
        <MailWarning aria-hidden="true" className="h-4 w-4 shrink-0" />
        <p className="min-w-0 flex-1">Hãy xác thực email {user.email} để tải lên bản ghi, thanh toán và mời thành viên.</p>
        <Button size="sm" variant="secondary" onClick={() => setOpen(true)}>
          Xác thực ngay
        </Button>
      </div>
      {open && (
        <Modal title="Xác thực email" subtitle={`Nhập mã gửi tới ${user.email}`} size="sm" onClose={() => setOpen(false)}>
          <form onSubmit={(event) => void submit(event)} className="space-y-4">
            {error && <Alert>{error}</Alert>}
            <OtpCodeField value={code} onChange={setCode} onSend={sendEmailVerification} sentHint={`Mã đã gửi tới ${user.email}.`} />
            <Button type="submit" variant="primary" className="w-full" loading={busy} disabled={!isCompleteOtp(code)}>
              Xác thực
            </Button>
          </form>
        </Modal>
      )}
    </>
  );
}
