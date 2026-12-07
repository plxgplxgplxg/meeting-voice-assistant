"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { HOME_PATH } from "@/lib/auth-redirect";

/**
 * Send a signed-in visitor from the landing page to their meetings.
 *
 * The landing page stays server-rendered for visitors; this island only acts once the
 * stored session has been confirmed.
 *
 * @returns Nothing; it renders no markup.
 */
export function SignedInRedirect(): null {
  const { user } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (user) router.replace(HOME_PATH);
  }, [user, router]);

  return null;
}
