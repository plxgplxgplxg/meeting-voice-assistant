"use client";

import React from "react";
import { ChangePasswordForm, ProfileInfoForm } from "@/components/profile/ProfileSections";

export default function ProfilePage() {
  return (
    <div className="space-y-6">
      <ProfileInfoForm />
      <ChangePasswordForm />
    </div>
  );
}
