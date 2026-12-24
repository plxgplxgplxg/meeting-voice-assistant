import React, { type ReactNode } from "react";
import { Alert } from "@/components/ui/Alert";

interface AuthFormShellProps {
  title: string;
  subtitle: string;
  error: string | null;
  footer: ReactNode;
  children: ReactNode;
}

/**
 * Heading, error banner, form and switch-page link shared by the login and register pages.
 *
 * The surrounding frame (brand panel, top bar) comes from the ``(auth)`` layout.
 *
 * @param props - Heading, supporting line, the current error, the footer link and the form.
 * @returns The form column.
 */
export function AuthFormShell({ title, subtitle, error, footer, children }: AuthFormShellProps) {
  return (
    <div className="w-full">
      <h1 className="text-[26px] font-semibold leading-tight tracking-tight text-ink sm:text-3xl sm:font-semibold">
        {title}
      </h1>
      <p className="mt-1.5 text-[13px] text-ink-muted sm:text-sm">{subtitle}</p>

      {error && <Alert className="mt-6">{error}</Alert>}

      <div className="mt-6 sm:mt-8">{children}</div>

      <p className="mt-6 text-center text-[13px] text-ink-muted sm:mt-8 sm:text-sm">{footer}</p>
    </div>
  );
}
