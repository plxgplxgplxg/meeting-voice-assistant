"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Share2, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { Button, buttonStyles } from "@/components/ui/Button";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { useCreateShareLink } from "@/hooks/useMeeting";
import { useTrashMeetings } from "@/hooks/useMeetingTrash";
import { useTranscript } from "@/hooks/useTranscript";
import { getErrorMessage } from "@/lib/api";
import { buildShareUrl } from "@/lib/share-token";
import type { Meeting, SharePermission } from "@/types/api";
import { ExportDropdown } from "./ExportDropdown";
import { MeetingStatusBadge } from "./MeetingStatusBadge";
import { ShareDialog } from "./ShareDialog";

interface MeetingHeaderProps {
  meeting: Meeting;
}

/**
 * Title bar of a meeting: back link, badges, metadata, share and export actions.
 *
 * @param props - The meeting to describe.
 * @returns The header with its share dialog.
 */
export function MeetingHeader({ meeting }: MeetingHeaderProps) {
  const transcript = useTranscript(meeting.id);
  const createShare = useCreateShareLink(meeting.id);
  const router = useRouter();
  const { trash } = useTrashMeetings();
  const [isTrashOpen, setIsTrashOpen] = useState(false);
  const [isShareOpen, setIsShareOpen] = useState(false);
  const [sharePermission, setSharePermission] = useState<SharePermission>("viewer");

  const shareUrl = createShare.data
    ? buildShareUrl(meeting.id, createShare.data.share_token)
    : null;

  const handleOpenShare = (): void => {
    createShare.reset();
    setIsShareOpen(true);
  };

  const handleChangePermission = (permission: SharePermission): void => {
    createShare.reset();
    setSharePermission(permission);
  };

  const handleMoveToTrash = (): void =>
    trash.mutate([meeting.id], { onSuccess: () => router.push("/trash") });

  return (
    <>
      {trash.isError && <Alert className="mb-3">{getErrorMessage(trash.error, "Không thể chuyển vào thùng rác.")}</Alert>}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex min-w-0 items-start gap-3">
          <Link
            href="/meetings"
            aria-label="Quay lại danh sách"
            className={buttonStyles({ variant: "secondary", size: "icon", className: "mt-0.5 shrink-0" })}
          >
            <ArrowLeft aria-hidden="true" className="h-4 w-4" />
          </Link>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-light tracking-tight text-ink">{meeting.title}</h1>
              {meeting.is_demo && <Badge tone="info">Dữ Liệu Mẫu</Badge>}
              <MeetingStatusBadge status={meeting.status} />
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-x-3 text-sm text-ink-muted">
              <span>Mã: {meeting.id.slice(0, 8)}</span>
              <span aria-hidden="true">•</span>
              <span>{new Date(meeting.created_at).toLocaleDateString("vi-VN")}</span>
              <span aria-hidden="true">•</span>
              <span>{transcript.data?.length ?? 0} lượt phát biểu</span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {meeting.my_permission === "manage" && (
            <Button onClick={handleOpenShare}>
              <Share2 aria-hidden="true" className="h-4 w-4" />
              <span>Chia Sẻ</span>
            </Button>
          )}

          <ExportDropdown meetingId={meeting.id} meetingTitle={meeting.title} />

          {meeting.my_permission === "manage" && (
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setIsTrashOpen(true)}
              aria-label="Chuyển vào thùng rác"
              title="Chuyển vào thùng rác"
              className="text-ink-muted hover:bg-danger-soft hover:text-danger-ink"
            >
              <Trash2 aria-hidden="true" className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {isTrashOpen && (
        <ConfirmDialog
          title="Chuyển vào thùng rác?"
          description={`"${meeting.title}" sẽ biến mất khỏi danh sách và bị xóa vĩnh viễn sau 30 ngày. Bạn có thể khôi phục trong thùng rác.`}
          confirmLabel="Chuyển vào thùng rác"
          isBusy={trash.isPending}
          onConfirm={handleMoveToTrash}
          onCancel={() => setIsTrashOpen(false)}
        />
      )}

      {isShareOpen && (
        <ShareDialog
          permission={sharePermission}
          onPermissionChange={handleChangePermission}
          shareUrl={shareUrl}
          isLoading={createShare.isPending}
          errorMessage={
            createShare.isError
              ? `Không thể tạo liên kết chia sẻ. ${getErrorMessage(createShare.error, "Vui lòng thử lại.")}`
              : null
          }
          onGenerate={() => createShare.mutate(sharePermission)}
          onClose={() => setIsShareOpen(false)}
        />
      )}
    </>
  );
}
