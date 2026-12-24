"use client";

import React from "react";
import { Download, FileText, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Spinner } from "@/components/ui/Spinner";
import { useArtifacts } from "@/hooks/useArtifacts";
import { getErrorMessage } from "@/lib/api";
import type { ArtifactKind } from "@/types/api";

interface ArtifactsPanelProps {
  meetingId: string;
  canDelete: boolean;
}

const KIND_LABELS: Record<ArtifactKind, string> = {
  minutes_docx: "Biên bản",
  minutes_txt: "Biên bản",
  email_draft: "Email",
  srt: "Phụ đề",
  vtt: "Phụ đề",
  json_export: "Dữ liệu",
  custom_md: "Tài liệu",
};

function formatSize(bytes: number): string {
  return bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

/**
 * Documents the assistant generated for the meeting, with download and delete.
 *
 * @param props - Meeting identifier and whether the viewer may delete (creator only).
 * @returns The artifacts list card.
 */
export function ArtifactsPanel({ meetingId, canDelete }: ArtifactsPanelProps) {
  const { artifacts, isLoading, error, download, remove } = useArtifacts(meetingId);
  const failure = download.error ?? remove.error;

  return (
    <Card className="h-full space-y-2.5 overflow-y-auto rounded-none shadow-none">
      {isLoading && <Spinner className="text-ink-muted" />}
      {error && <p className="text-sm text-danger-ink">Không thể tải danh sách tài liệu. {getErrorMessage(error, "")}</p>}
      {failure && <p className="text-sm font-medium text-danger-ink">{getErrorMessage(failure, "Thao tác thất bại.")}</p>}

      {!isLoading && !error && artifacts.length === 0 && (
        <p className="text-sm text-ink-muted">Chưa có tài liệu nào</p>
      )}

      {artifacts.map((artifact) => (
        <div key={artifact.id} className="flex items-center gap-3 rounded-xl bg-surface p-3">
          <FileText aria-hidden="true" className="h-5 w-5 shrink-0 text-ink-muted" />
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-ink">{artifact.title}</p>
            <p className="text-xs text-ink-muted">
              {KIND_LABELS[artifact.kind]} • {formatSize(artifact.size_bytes)} •{" "}
              {new Date(artifact.created_at).toLocaleString("vi-VN")}
            </p>
          </div>
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={() => download.mutate(artifact)}
            disabled={download.isPending}
            aria-label="Tải xuống"
          >
            <Download aria-hidden="true" className="h-4 w-4" />
          </Button>
          {canDelete && (
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() => {
                if (confirm("Xóa tài liệu này?")) remove.mutate(artifact.id);
              }}
              disabled={remove.isPending}
              aria-label="Xóa"
              className="text-danger-ink hover:bg-danger-soft"
            >
              <Trash2 aria-hidden="true" className="h-4 w-4" />
            </Button>
          )}
        </div>
      ))}
    </Card>
  );
}
