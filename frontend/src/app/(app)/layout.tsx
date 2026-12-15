import { cookies } from "next/headers";
import { I18nProvider } from "@/lib/i18n/I18nProvider";
import React, { Suspense } from "react";
import { AppShell } from "@/components/layout/AppShell";

export default async function AppLayout({ children }: { children: React.ReactNode }) {
  const locale = (await cookies()).get("mv-lang")?.value === "en" ? "en" : "vi";
  return (
    <Suspense fallback={null}>
      <I18nProvider initial={locale}><AppShell>{children}</AppShell></I18nProvider>
    </Suspense>
  );
}
