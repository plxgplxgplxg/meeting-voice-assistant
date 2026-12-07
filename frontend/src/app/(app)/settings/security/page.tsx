"use client";

import React from "react";
import { DeleteAccountCard, LoginHistoryCard, SessionsCard } from "@/components/profile/SecuritySections";

export default function SecurityPage() {
  return (
    <div className="space-y-6">
      <SessionsCard />
      <LoginHistoryCard />
      <DeleteAccountCard />
    </div>
  );
}
