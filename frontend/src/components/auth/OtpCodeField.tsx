"use client";

import React from "react";
import { KeyRound } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { useOtpSender } from "@/hooks/useOtpSender";
import { OTP_LENGTH, otpButtonLabel, sanitizeOtp } from "@/lib/otp";
import type { OtpSendResult } from "@/types/api";

interface OtpCodeFieldProps {
  value: string;
  onChange: (code: string) => void;
  /** Emails a new code; called when the user presses the send button. */
  onSend: () => Promise<OtpSendResult>;
  label?: string;
  /** Hint under the field once a code was sent, e.g. which address received it. */
  sentHint?: string;
  disabled?: boolean;
}

/**
 * Six-digit code input with its own "send code" button and resend countdown.
 *
 * @param props - Current value, change handler, the function that emails a code and optional texts.
 * @returns The field with its button.
 */
export function OtpCodeField({
  value,
  onChange,
  onSend,
  label = "Mã xác nhận (6 số)",
  sentHint,
  disabled,
}: OtpCodeFieldProps) {
  const sender = useOtpSender(onSend);
  const cooling = sender.secondsLeft > 0;

  return (
    <div className="space-y-2">
      <div className="flex items-end gap-2">
        <div className="min-w-0 flex-1">
          <TextField
            label={label}
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={OTP_LENGTH}
            required
            leadingIcon={KeyRound}
            value={value}
            disabled={disabled}
            onChange={(event) => onChange(sanitizeOtp(event.target.value))}
          />
        </div>
        <Button
          type="button"
          variant="secondary"
          className="h-10 shrink-0"
          loading={sender.busy}
          disabled={disabled || cooling}
          onClick={() => void sender.trigger()}
        >
          {otpButtonLabel(sender.secondsLeft, sender.hasSent)}
        </Button>
      </div>
      {sender.error && <Alert>{sender.error}</Alert>}
      {sender.hasSent && !sender.error && (
        <p className="text-xs text-ink-muted">{sentHint ?? "Mã đã được gửi tới email của bạn và có hiệu lực 10 phút."}</p>
      )}
    </div>
  );
}
