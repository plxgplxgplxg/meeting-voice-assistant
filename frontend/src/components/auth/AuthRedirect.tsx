"use client";

import { useEffect } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { safeNextPath } from "@/lib/auth-redirect";

/** Sign-in callbacks navigate to the destination they stored themselves. */
const OAUTH_CALLBACK_PREFIX = "/auth/";

/**
 * Move an already signed-in visitor off the login and register pages.
 *
 * It targets the same destination the forms use after a successful submit, so both
 * navigations agree when signing in flips the user state. OAuth callback pages are left alone
 * because they restore a destination kept outside the URL.
 *
 * @returns Nothing; it renders no markup.
 */
export function AuthRedirect(): null {
  const { user } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const next = useSearchParams().get("next");
  const ownsRedirect = pathname.startsWith(OAUTH_CALLBACK_PREFIX);

  useEffect(() => {
    if (user && !ownsRedirect) router.replace(safeNextPath(next));
  }, [user, ownsRedirect, router, next]);

  return null;
}
