"use client";

import React from "react";
import { WorkspaceAssistant } from "@/components/assistant/WorkspaceAssistant";
import { PageHeader } from "@/components/ui/PageHeader";

/**
 * Workspace assistant page: ask once, get answers drawn from every recording.
 *
 * @returns The assistant page.
 */
export default function AssistantPage() {
  return (
    <div className="space-y-6">
      <PageHeader title="Trợ Lý" />
      <WorkspaceAssistant />
    </div>
  );
}
