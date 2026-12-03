"use client";

import React, { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, Download, File, FileCode, FileText, Lock } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { MenuItem, PopoverPanel } from "@/components/ui/Popover";
import { Spinner } from "@/components/ui/Spinner";
import { useDismiss } from "@/hooks/useDismiss";
import { getErrorMessage } from "@/lib/api";
import { downloadMeetingExport, listMeetingExportFormats } from "@/lib/api/meetings";
import { queryKeys } from "@/lib/query-keys";
import { useShareToken } from "@/lib/share-token";
import type { ExportFormat } from "@/types/api";

interface ExportDropdownProps {
  meetingId: string;
  meetingTitle?: string;
}

const EXPORT_OPTIONS: { type: ExportFormat; label: string; icon: typeof File }[] = [
  { type: "docx", label: "Microsoft Word (.docx)", icon: FileText },
  { type: "txt", label: "Văn bản (.txt)", icon: File },
  { type: "srt", label: "Phụ đề SubRip (.srt)", icon: FileCode },
  { type: "vtt", label: "Phụ đề WebVTT (.vtt)", icon: FileCode },
  { type: "json", label: "Dữ liệu JSON (.json)", icon: FileCode },
];

/**
 * Menu button that downloads the meeting in one of the export formats.
 *
 * Formats outside the meeting owner's plan stay visible but locked.
 *
 * @param props - Meeting id and title (used to name the file).
 * @returns The dropdown.
 */
export function ExportDropdown({
  meetingId,
  meetingTitle = "cuoc_hop",
}: ExportDropdownProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [downloadingType, setDownloadingType] = useState<ExportFormat | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const shareToken = useShareToken();
  const { data: formats } = useQuery({
    queryKey: queryKeys.exportFormats(meetingId, shareToken),
    queryFn: () => listMeetingExportFormats(meetingId),
    enabled: isOpen,
  });
  const allowedFormats = formats ? new Set(formats) : null;

  useDismiss(containerRef, isOpen, () => setIsOpen(false));

  const handleDownload = async (type: ExportFormat) => {
    setDownloadingType(type);
    setErrorMessage(null);
    try {
      const sanitizedTitle = meetingTitle
        .toLowerCase()
        .replace(/[^a-z0-9]/gi, "_")
        .slice(0, 30);
      const filename = `${sanitizedTitle}_${type}.${type}`;
      await downloadMeetingExport(meetingId, type, filename);
      setIsOpen(false);
    } catch (error: unknown) {
      setErrorMessage(getErrorMessage(error, "Không thể tải tệp xuất bản ghi."));
    } finally {
      setDownloadingType(null);
    }
  };

  return (
    <div className="relative" ref={containerRef}>
      <Button
        variant="primary"
        onClick={() => setIsOpen(!isOpen)}
        aria-haspopup="menu"
        aria-expanded={isOpen}
      >
        <Download aria-hidden="true" className="h-4 w-4" />
        <span>Xuất Bản Ghi</span>
        <ChevronDown aria-hidden="true" className="h-4 w-4 opacity-70" />
      </Button>

      {isOpen && (
        <PopoverPanel className="right-0 w-72">
          {errorMessage && (
            <p role="alert" className="px-3 py-1.5 text-[13px] font-medium text-danger-ink">
              {errorMessage}
            </p>
          )}

          {EXPORT_OPTIONS.map(({ type, label, icon: Icon }) => {
            const isDownloading = downloadingType === type;
            const isLocked = allowedFormats !== null && !allowedFormats.has(type);

            return (
              <MenuItem
                key={type}
                onClick={() => handleDownload(type)}
                disabled={isDownloading || isLocked}
                title={isLocked ? "Định dạng này cần gói trả phí" : undefined}
                className="justify-start gap-3"
              >
                {isDownloading ? (
                  <Spinner />
                ) : (
                  <Icon aria-hidden="true" className="h-4 w-4 shrink-0 text-ink-muted" />
                )}
                <span className="flex-1">{label}</span>
                {isLocked && (
                  <span className="flex shrink-0 items-center gap-1 text-xs text-ink-muted">
                    <Lock aria-hidden="true" className="h-3 w-3" />
                    <span>Gói trả phí</span>
                  </span>
                )}
              </MenuItem>
            );
          })}
        </PopoverPanel>
      )}
    </div>
  );
}
