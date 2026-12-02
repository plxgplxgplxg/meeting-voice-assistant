"use client";

import React from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { AlertCircle, ArrowLeft, RefreshCw } from "lucide-react";
import { Button, buttonStyles } from "@/components/ui/Button";
import { PageSpinner } from "@/components/ui/Spinner";
import { MeetingHeader } from "@/components/meeting/MeetingHeader";
import { MeetingStatusBanner } from "@/components/meeting/MeetingStatusBanner";
import { MeetingWorkspace } from "@/components/meeting/MeetingWorkspace";
import { useMeeting } from "@/hooks/useMeeting";
import { getErrorMessage, isApiError } from "@/lib/api";
import { ShareTokenProvider } from "@/lib/share-token";

function MeetingDetail({ meetingId }: { meetingId: string }) {
  const { data: meeting, isLoading, error, refetch } = useMeeting(meetingId);

  if (isLoading) return <PageSpinner className="py-24" />;

  if (!meeting) {
    const isDenied = isApiError(error) && error.status >= 400 && error.status < 500;
    return (
      <div className="mx-auto max-w-md space-y-4 py-16 text-center">
        <AlertCircle aria-hidden="true" className="mx-auto h-10 w-10 text-danger" />
        <h2 className="text-xl font-medium tracking-tight text-ink">
          {isDenied ? "Không Tìm Thấy Cuộc Họp" : "Không Tải Được Cuộc Họp"}
        </h2>
        <p className="text-sm text-ink-muted">
          {getErrorMessage(error, "Cuộc họp không tồn tại hoặc bạn không có quyền truy cập.")}
        </p>
        <div className="flex justify-center gap-2">
          {!isDenied && (
            <Button onClick={() => void refetch()}>
              <RefreshCw aria-hidden="true" className="h-4 w-4" />
              <span>Thử Lại</span>
            </Button>
          )}
          <Link href="/" className={buttonStyles({ variant: "primary" })}>
            <ArrowLeft aria-hidden="true" className="h-4 w-4" />
            <span>Trang Chủ</span>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <MeetingHeader meeting={meeting} />
      <MeetingStatusBanner meeting={meeting} />
      <MeetingWorkspace meeting={meeting} />
    </div>
  );
}

export default function MeetingDetailPage() {
  const { id } = useParams<{ id: string }>();
  const shareToken = useSearchParams().get("share");

  return (
    <ShareTokenProvider token={shareToken}>
      <MeetingDetail meetingId={id} />
    </ShareTokenProvider>
  );
}
