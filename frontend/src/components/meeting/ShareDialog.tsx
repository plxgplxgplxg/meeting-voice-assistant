"use client";

import React from "react";
import { Check, Copy } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { Spinner } from "@/components/ui/Spinner";
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard";
import { cn } from "@/lib/utils";
import type { SharePermission } from "@/types/api";

interface ShareDialogProps {
  permission: SharePermission;
  onPermissionChange: (permission: SharePermission) => void;
  shareUrl: string | null;
  isLoading: boolean;
  errorMessage: string | null;
  onGenerate: () => void;
  onClose: () => void;
}

const PERMISSION_OPTIONS: { value: SharePermission; label: string; hint: string }[] = [
  { value: "viewer", label: "Chỉ xem", hint: "Đọc transcript, tóm tắt và hỏi đáp" },
  { value: "editor", label: "Được chỉnh sửa", hint: "Sửa transcript và việc cần làm" },
];

/**
 * Dialog that issues a guest link of a meeting with a chosen permission.
 *
 * Every link is independent: creating an editor link never widens a viewer link sent
 * earlier. The link is shown once, right after it is created. Mount it only while open.
 *
 * @param props - Permission choice, link state, generate handler and close handler.
 * @returns The dialog.
 */
export function ShareDialog({
  permission,
  onPermissionChange,
  shareUrl,
  isLoading,
  errorMessage,
  onGenerate,
  onClose,
}: ShareDialogProps) {
  const { copiedKey, failed, copy } = useCopyToClipboard<"link">();

  return (
    <Modal title="Chia Sẻ Cuộc Họp" onClose={onClose}>
      <div role="radiogroup" aria-label="Quyền của liên kết" className="mb-4 space-y-2">
        {PERMISSION_OPTIONS.map((option) => (
          <label
            key={option.value}
            className={cn(
              "flex cursor-pointer items-start gap-3 rounded-xl p-3.5 transition-shadow",
              permission === option.value
                ? "bg-surface shadow-[inset_0_0_0_1.5px_#0f0f10]"
                : "shadow-[inset_0_0_0_1px_#e5e2de] hover:bg-surface/60"
            )}
          >
            <input
              type="radio"
              name="share-permission"
              value={option.value}
              checked={permission === option.value}
              onChange={() => onPermissionChange(option.value)}
              className="mt-1 accent-ink"
            />
            <span>
              <span className="block text-sm font-medium text-ink">{option.label}</span>
              <span className="block text-[13px] text-ink-muted">{option.hint}</span>
            </span>
          </label>
        ))}
      </div>

      <Button variant="primary" size="lg" onClick={onGenerate} disabled={isLoading} className="mb-4 w-full">
        {shareUrl ? "Tạo Liên Kết Mới" : "Tạo Liên Kết"}
      </Button>

      {isLoading && (
        <div className="flex items-center gap-2 py-3 text-sm text-ink-soft">
          <Spinner />
          <span>Đang tạo liên kết</span>
        </div>
      )}

      {errorMessage && !isLoading && (
        <Alert
          action={
            <Button size="sm" onClick={onGenerate} className="shrink-0">
              Thử Lại
            </Button>
          }
        >
          {errorMessage}
        </Alert>
      )}

      {shareUrl && !isLoading && (
        <>
          <div className="flex items-center gap-2 rounded-xl bg-surface p-2 pl-3.5">
            <input
              type="text"
              readOnly
              value={shareUrl}
              aria-label="Liên kết chia sẻ"
              className="flex-1 truncate bg-transparent font-mono text-xs text-ink outline-none"
            />
            <Button variant="primary" size="sm" onClick={() => void copy("link", shareUrl)} className="shrink-0">
              {copiedKey === "link" ? (
                <>
                  <Check aria-hidden="true" className="h-3.5 w-3.5" />
                  <span>Đã Chép</span>
                </>
              ) : (
                <>
                  <Copy aria-hidden="true" className="h-3.5 w-3.5" />
                  <span>Sao Chép</span>
                </>
              )}
            </Button>
          </div>
          {failed && (
            <p role="alert" className="mt-2 text-[13px] font-medium text-danger-ink">
              Không thể sao chép, hãy chọn và chép thủ công
            </p>
          )}
        </>
      )}
    </Modal>
  );
}
