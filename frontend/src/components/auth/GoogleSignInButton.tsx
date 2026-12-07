"use client";

import React, { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { getErrorMessage } from "@/lib/api";
import { getAuthProviders, getGoogleAuthorizeUrl } from "@/lib/api/account";

const NEXT_KEY = "google_sign_in_next";

/**
 * Remember where to go after Google sends the browser back, and read it once.
 *
 * @returns The stored destination, or null.
 */
export function takeGoogleNext(): string | null {
  const value = sessionStorage.getItem(NEXT_KEY);
  sessionStorage.removeItem(NEXT_KEY);
  return value;
}

interface GoogleSignInButtonProps {
  next: string | null;
  onError: (message: string) => void;
}

function GoogleMark() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4">
      <path fill="#4285F4" d="M22.5 12.27c0-.79-.07-1.54-.2-2.27H12v4.3h5.9a5.05 5.05 0 0 1-2.19 3.31v2.75h3.55c2.08-1.91 3.28-4.73 3.28-8.09z" />
      <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.55-2.75c-.98.66-2.24 1.06-3.73 1.06-2.87 0-5.3-1.94-6.17-4.55H2.15v2.84A11 11 0 0 0 12 23z" />
      <path fill="#FBBC05" d="M5.83 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.15a11 11 0 0 0 0 9.88l3.68-2.84z" />
      <path fill="#EA4335" d="M12 5.35c1.62 0 3.07.56 4.21 1.65l3.15-3.15C17.45 2.09 14.97 1 12 1A11 11 0 0 0 2.15 7.06L5.83 9.9C6.7 7.29 9.13 5.35 12 5.35z" />
    </svg>
  );
}

/**
 * "Continue with Google" button, shown only when the deployment has Google sign-in enabled.
 * It asks the backend for the consent URL and sends the browser there.
 *
 * @param props - The page to return to after sign-in and an error callback.
 * @returns The divider and button.
 */
export function GoogleSignInButton({ next, onError }: GoogleSignInButtonProps) {
  const [busy, setBusy] = useState(false);
  const [enabled, setEnabled] = useState(false);

  useEffect(() => {
    void getAuthProviders()
      .then((providers) => setEnabled(providers.google))
      .catch(() => setEnabled(false));
  }, []);

  const start = async () => {
    setBusy(true);
    try {
      if (next) sessionStorage.setItem(NEXT_KEY, next);
      window.location.assign(await getGoogleAuthorizeUrl());
    } catch (error: unknown) {
      onError(getErrorMessage(error, "Không thể bắt đầu đăng nhập Google."));
      setBusy(false);
    }
  };

  if (!enabled) return null;
  return (
    <div className="mt-5">
      <div className="mb-4 flex items-center gap-3 text-xs text-ink-muted">
        <span className="h-px flex-1 bg-line" />
        hoặc
        <span className="h-px flex-1 bg-line" />
      </div>
      <Button variant="secondary" size="lg" className="w-full" loading={busy} onClick={() => void start()}>
        <GoogleMark />
        Tiếp tục với Google
      </Button>
    </div>
  );
}
