"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ListChecks, Share2, Trash2 } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button, buttonStyles } from "@/components/ui/Button";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { useCreateShareLink } from "@/hooks/useMeeting";
import { useTrashMeetings } from "@/hooks/useMeetingTrash";
import { getErrorMessage } from "@/lib/api";
import { buildShareUrl } from "@/lib/share-token";
import type { Meeting, SharePermission } from "@/types/api";
import { ReviewTasksDialog } from "@/components/meeting-centric/ReviewTasksDialog";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { formatDuration } from "@/lib/utils";
import { ExportDropdown } from "./ExportDropdown";
import { ShareDialog } from "./ShareDialog";

interface MeetingHeaderProps {
  meeting: Meeting;
}

/**
 * Row under the page title: when the meeting took place, then review, share and export.
 *
 * @param props - The meeting to describe.
 * @returns The row with the dialogs it opens.
 */
export function MeetingHeader({ meeting }: MeetingHeaderProps) {
  const createShare = useCreateShareLink(meeting.id);
  const router = useRouter();
  const { trash } = useTrashMeetings();
  const { t, locale } = useI18n();
  const [isReviewOpen, setIsReviewOpen] = useState(false);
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
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm tabular-nums text-ink-muted">
          {new Date(meeting.scheduled_start ?? meeting.created_at).toLocaleDateString(locale === "vi" ? "vi-VN" : "en", { weekday: "long", day: "numeric", month: "numeric", year: "numeric" })}
          {meeting.duration_seconds > 0 && `, ${locale === "vi" ? "dài " : ""}${formatDuration(meeting.duration_seconds)}`}
        </p>
        <div className="flex items-center gap-2">
          {meeting.phase === "live" && (
            <Link href={`/meetings/${meeting.id}/room`} className={buttonStyles({ variant: "primary" })}>{t("join")}</Link>
          )}
          {meeting.my_permission === "manage" && meeting.phase === "ready" && (
            <Button variant="primary" onClick={() => setIsReviewOpen(true)}>
              <ListChecks aria-hidden="true" className="h-4 w-4" />
              <span>{t("review_tasks")}</span>
            </Button>
          )}
          {meeting.my_permission === "manage" && (
            <Button onClick={handleOpenShare}>
              <Share2 aria-hidden="true" className="h-4 w-4" />
              <span className="hidden sm:inline">{t("share")}</span>
            </Button>
          )}

          <ExportDropdown meetingId={meeting.id} />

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

      {isReviewOpen && (
        <ReviewTasksDialog meetingId={meeting.id} participants={meeting.participants ?? []} onClose={() => setIsReviewOpen(false)} />
      )}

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
