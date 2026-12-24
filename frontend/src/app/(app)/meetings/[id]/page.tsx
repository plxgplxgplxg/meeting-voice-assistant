"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { AlertCircle, ArrowLeft, RefreshCw } from "lucide-react";
import { Button, buttonStyles } from "@/components/ui/Button";
import { PageSpinner } from "@/components/ui/Spinner";
import { UpcomingMeeting } from "@/components/meeting-centric/UpcomingMeeting";
import { MeetingHeader } from "@/components/meeting/MeetingHeader";
import { MeetingStatusBanner } from "@/components/meeting/MeetingStatusBanner";
import { MeetingWorkspace } from "@/components/meeting/MeetingWorkspace";
import { isMeetingActive, useMeeting } from "@/hooks/useMeeting";
import { useMeetingEvents } from "@/hooks/useMeetingEvents";
import { getErrorMessage, isApiError } from "@/lib/api";
import { ShareTokenProvider } from "@/lib/share-token";

function MeetingDetail({ meetingId }: { meetingId: string }) {
  const [streamOpen, setStreamOpen] = useState(false);
  const { data: meeting, isLoading, error, refetch } = useMeeting(meetingId, streamOpen);
  const events = useMeetingEvents(meetingId, meeting !== undefined && isMeetingActive(meeting));
  const connected = events.connected;
  if (connected !== streamOpen) setStreamOpen(connected);

  if (isLoading) return <PageSpinner className="py-24" />;

  if (!meeting) {
    const isDenied = isApiError(error) && error.status >= 400 && error.status < 500;
    return (
      <div className="mx-auto max-w-md space-y-4 py-16 text-center">
        <AlertCircle aria-hidden="true" className="mx-auto h-10 w-10 text-danger" />
        <h2 className="text-xl font-medium tracking-tight text-ink">
          {isDenied ? "Không tìm thấy bản ghi" : "Không tải được bản ghi"}
        </h2>
        <p className="text-sm text-ink-muted">
          {getErrorMessage(error, "Bản ghi không tồn tại hoặc bạn không có quyền truy cập.")}
        </p>
        <div className="flex justify-center gap-2">
          {!isDenied && (
            <Button onClick={() => void refetch()}>
              <RefreshCw aria-hidden="true" className="h-4 w-4" />
              <span>Thử lại</span>
            </Button>
          )}
          <Link href="/meetings" className={buttonStyles({ variant: "primary" })}>
            <ArrowLeft aria-hidden="true" className="h-4 w-4" />
            <span>Trang chủ</span>
          </Link>
        </div>
      </div>
    );
  }

  if (meeting.phase === "scheduled" || meeting.phase === "draft") return <UpcomingMeeting meeting={meeting} />;

  return (
    <div className="space-y-4">
      <MeetingStatusBanner meeting={meeting} />
      <MeetingHeader meeting={meeting} />
      <MeetingWorkspace meeting={meeting} streamed={events} />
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
