"use client";

import React from "react";
import { ChangePasswordForm, ProfileInfoForm } from "@/components/profile/ProfileSections";
import { PageHeader } from "@/components/ui/PageHeader";

export default function ProfilePage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader title="Cài Đặt Hồ Sơ" />
      <ProfileInfoForm />
      <ChangePasswordForm />
    </div>
  );
}
