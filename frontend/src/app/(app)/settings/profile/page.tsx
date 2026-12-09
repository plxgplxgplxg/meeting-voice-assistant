"use client";

import React from "react";
import { ChangeEmailForm, ChangePasswordForm, ProfileInfoForm } from "@/components/profile/ProfileSections";

export default function ProfilePage() {
  return (
    <div className="space-y-6">
      <ProfileInfoForm />
      <ChangeEmailForm />
      <ChangePasswordForm />
    </div>
  );
}
