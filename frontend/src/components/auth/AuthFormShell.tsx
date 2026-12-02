import React, { type ReactNode } from "react";
import { Alert } from "@/components/ui/Alert";
import { Card } from "@/components/ui/Card";

interface AuthFormShellProps {
  title: string;
  subtitle: string;
  error: string | null;
  footer: ReactNode;
  children: ReactNode;
}

/**
 * Centered card shared by the login and register pages.
 *
 * @param props - Heading, supporting line, the current error, the footer link and the form.
 * @returns The page body.
 */
export function AuthFormShell({ title, subtitle, error, footer, children }: AuthFormShellProps) {
  return (
    <div className="mx-auto mt-8 w-full max-w-md">
      <Card className="p-8">
        <h1 className="text-3xl font-light tracking-tight text-ink">{title}</h1>
        <p className="mt-1.5 text-sm text-ink-muted">{subtitle}</p>

        {error && <Alert className="mt-6">{error}</Alert>}

        <div className="mt-6">{children}</div>

        <div className="mt-6 border-t border-line pt-5 text-center text-sm text-ink-muted">{footer}</div>
      </Card>
    </div>
  );
}
