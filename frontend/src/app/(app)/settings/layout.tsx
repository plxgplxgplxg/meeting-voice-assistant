"use client";

import React from "react";
import { usePathname, useRouter } from "next/navigation";
import { PageHeader } from "@/components/ui/PageHeader";
import { TabBar } from "@/components/ui/TabBar";

const TABS = [
  { key: "/settings/profile", label: "Hồ sơ" },
  { key: "/settings/security", label: "Bảo mật" },
  { key: "/settings/billing", label: "Gói cước" },
  { key: "/settings/integrations", label: "Kết nối" },
] as const;

type SettingsTab = (typeof TABS)[number]["key"];

/**
 * Frame of the account settings: a title and the tabs of each settings page.
 *
 * @param props - The active settings page.
 * @returns The settings layout.
 */
export default function SettingsLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const active: SettingsTab = TABS.find((tab) => pathname.startsWith(tab.key))?.key ?? "/settings/profile";

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader title="Cài đặt tài khoản" />
      <TabBar label="Cài đặt tài khoản" items={TABS} value={active} onChange={(key) => router.push(key)} />
      {children}
    </div>
  );
}
