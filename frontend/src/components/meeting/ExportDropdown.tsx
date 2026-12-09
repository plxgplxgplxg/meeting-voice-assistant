"use client";

import React, { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, Download, File, FileCode, FileSpreadsheet, FileText, Lock } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { MenuItem, PopoverPanel } from "@/components/ui/Popover";
import { Spinner } from "@/components/ui/Spinner";
import { useDismiss } from "@/hooks/useDismiss";
import { getErrorMessage } from "@/lib/api";
import { downloadArtifact, generateFromTemplate, listDocumentTemplates } from "@/lib/api/artifacts";
import { downloadMeetingExport, listMeetingExportFormats } from "@/lib/api/meetings";
import { queryKeys } from "@/lib/query-keys";
import { useShareToken } from "@/lib/share-token";
import type { DocumentTemplate, ExportFormat } from "@/types/api";

interface ExportDropdownProps {
  meetingId: string;
}

const EXPORT_OPTIONS: { type: ExportFormat; label: string; icon: typeof File }[] = [
  { type: "docx", label: "Microsoft Word (.docx)", icon: FileText },
  { type: "txt", label: "Văn bản (.txt)", icon: File },
  { type: "srt", label: "Phụ đề SubRip (.srt)", icon: FileCode },
  { type: "vtt", label: "Phụ đề WebVTT (.vtt)", icon: FileCode },
  { type: "json", label: "Dữ liệu JSON (.json)", icon: FileCode },
];

const TEMPLATE_ICONS: Record<string, typeof File> = {
  docx: FileText,
  xlsx: FileSpreadsheet,
  md: FileCode,
  json: FileCode,
};

/**
 * Menu button that downloads the meeting in one of the export formats.
 *
 * Formats outside the meeting owner's plan stay visible but locked.
 *
 * The file name comes from the server (title, date and extension); the generic name
 * below is only a fallback when the response carries none.
 *
 * @param props - Meeting id.
 * @returns The dropdown.
 */
export function ExportDropdown({ meetingId }: ExportDropdownProps) {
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
  const [busyTemplate, setBusyTemplate] = useState<string | null>(null);
  const { data: templates } = useQuery({
    queryKey: [...queryKeys.exportFormats(meetingId, shareToken), "templates"],
    queryFn: () => listDocumentTemplates(meetingId),
    enabled: isOpen,
  });

  const handleTemplate = async (template: DocumentTemplate) => {
    setBusyTemplate(template.id);
    setErrorMessage(null);
    try {
      const artifact = await generateFromTemplate(meetingId, template.id);
      await downloadArtifact(meetingId, artifact);
      setIsOpen(false);
    } catch (error: unknown) {
      setErrorMessage(getErrorMessage(error, "Không thể tạo tài liệu từ mẫu."));
    } finally {
      setBusyTemplate(null);
    }
  };

  useDismiss(containerRef, isOpen, () => setIsOpen(false));

  const handleDownload = async (type: ExportFormat) => {
    setDownloadingType(type);
    setErrorMessage(null);
    try {
      await downloadMeetingExport(meetingId, type, `Tai lieu ban ghi.${type}`);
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

          {templates && templates.length > 0 && (
            <>
              <p className="mt-1 border-t border-line px-3 pb-1 pt-2.5 text-xs font-medium text-ink-muted">Mẫu tài liệu</p>
              {templates.map((template) => {
                const Icon = TEMPLATE_ICONS[template.format] ?? File;
                return (
                  <MenuItem
                    key={template.id}
                    onClick={() => void handleTemplate(template)}
                    disabled={busyTemplate === template.id || template.locked}
                    title={template.locked ? "Mẫu này cần gói trả phí" : template.description}
                    className="justify-start gap-3"
                  >
                    {busyTemplate === template.id ? (
                      <Spinner />
                    ) : (
                      <Icon aria-hidden="true" className="h-4 w-4 shrink-0 text-ink-muted" />
                    )}
                    <span className="flex-1">{template.title}</span>
                    {template.locked && (
                      <span className="flex shrink-0 items-center gap-1 text-xs text-ink-muted">
                        <Lock aria-hidden="true" className="h-3 w-3" />
                        <span>Gói trả phí</span>
                      </span>
                    )}
                  </MenuItem>
                );
              })}
            </>
          )}
        </PopoverPanel>
      )}
    </div>
  );
}
