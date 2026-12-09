"use client";

import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "@/lib/api";
import type { OtpSendResult } from "@/types/api";

/**
 * Sends a one-time code and enforces the resend delay the backend reports.
 *
 * @param send - Calls the endpoint that emails the code.
 * @param failureMessage - Shown when sending fails without a server message.
 * @returns ``send`` to trigger it, the seconds left before another request, whether one was sent,
 *   a busy flag and the last error.
 */
export function useOtpSender(send: () => Promise<OtpSendResult>, failureMessage = "Không thể gửi mã.") {
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [hasSent, setHasSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (secondsLeft <= 0) return;
    const timer = window.setTimeout(() => setSecondsLeft((value) => value - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [secondsLeft]);

  const trigger = useCallback(async (): Promise<boolean> => {
    setBusy(true);
    setError(null);
    try {
      const result = await send();
      setSecondsLeft(result.retry_after);
      setHasSent(true);
      return true;
    } catch (cause: unknown) {
      setError(getErrorMessage(cause, failureMessage));
      return false;
    } finally {
      setBusy(false);
    }
  }, [send, failureMessage]);

  return { trigger, secondsLeft, hasSent, busy, error };
}
