"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { takeGoogleNext } from "@/components/auth/GoogleSignInButton";
import { Alert } from "@/components/ui/Alert";
import { PageSpinner } from "@/components/ui/Spinner";
import { getErrorMessage } from "@/lib/api";
import { exchangeGoogleCode } from "@/lib/api/account";
import { useAuth } from "@/lib/auth-context";
import { safeNextPath } from "@/lib/auth-redirect";
import { localizeApiError } from "@/lib/error-messages";

/**
 * Landing page of the Google redirect: trades the one-time code in the URL fragment for tokens.
 *
 * The fragment never reaches a server or a log, and the code works once for a minute.
 *
 * @returns A spinner, or the reason sign-in failed.
 */
export default function GoogleCallbackPage() {
  const router = useRouter();
  const { signInWithTokens } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const params = new URLSearchParams(window.location.hash.slice(1));
    window.history.replaceState(null, "", window.location.pathname);
    const code = params.get("code");
    const failure = params.get("error");
    if (!code) {
      const reason = localizeApiError(failure?.toUpperCase() ?? undefined, "Đăng nhập Google không thành công.");
      queueMicrotask(() => setError(reason));
      return;
    }
    exchangeGoogleCode(code)
      .then((tokens) => signInWithTokens(tokens))
      .then(() => router.replace(safeNextPath(takeGoogleNext())))
      .catch((e: unknown) => setError(getErrorMessage(e, "Đăng nhập Google không thành công.")));
  }, [router, signInWithTokens]);

  if (error) {
    return (
      <div className="mx-auto mt-8 w-full max-w-md space-y-4">
        <Alert>{error}</Alert>
        <Link href="/login" className="text-sm text-ink underline underline-offset-4">
          Quay lại đăng nhập
        </Link>
      </div>
    );
  }
  return <PageSpinner className="py-24" />;
}
