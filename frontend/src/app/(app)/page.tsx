"use client";

import React, { useMemo, useState } from "react";
import { FileAudio, Search, UploadCloud } from "lucide-react";
import { MeetingRow } from "@/components/dashboard/MeetingRow";
import { ProcessingBanner } from "@/components/dashboard/ProcessingBanner";
import { UploadMeetingModal } from "@/components/dashboard/UploadMeetingModal";
import { ProjectSelector } from "@/components/project/ProjectSelector";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Field";
import { PageHeader } from "@/components/ui/PageHeader";
import { SegmentedControl, type Segment } from "@/components/ui/SegmentedControl";
import { PageSpinner } from "@/components/ui/Spinner";
import { useMeetings } from "@/hooks/useMeetings";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { isProcessingStatus } from "@/lib/meeting-status";
import type { Meeting, Project } from "@/types/api";

type StatusFilter = "all" | "ready" | "processing";

const STATUS_FILTERS: readonly Segment<StatusFilter>[] = [
  { key: "all", label: "Tất Cả" },
  { key: "ready", label: "Đã Xong" },
  { key: "processing", label: "Đang Xử Lý" },
];

function matchesFilters(meeting: Meeting, query: string, status: StatusFilter): boolean {
  if (status === "ready" && meeting.status !== "ready") return false;
  if (status === "processing" && !isProcessingStatus(meeting.status)) return false;
  return !query || meeting.title.toLowerCase().includes(query);
}

export default function MeetingsDashboard() {
  const { isLoading: isAuthLoading } = useAuth();
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const meetingsQuery = useMeetings(selectedProjectId);

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  const meetings = useMemo(() => meetingsQuery.data ?? [], [meetingsQuery.data]);
  const isLoading = isAuthLoading || meetingsQuery.isLoading;

  const query = searchQuery.trim().toLowerCase();
  const filteredMeetings = useMemo(
    () => meetings.filter((meeting) => matchesFilters(meeting, query, statusFilter)),
    [meetings, query, statusFilter]
  );
  const activeProcessingMeeting = useMemo(
    () => meetings.find((meeting) => isProcessingStatus(meeting.status)),
    [meetings]
  );
  const isFiltering = query !== "" || statusFilter !== "all";

  const openUpload = (): void => setIsUploadOpen(true);
  const clearFilters = (): void => {
    setSearchQuery("");
    setStatusFilter("all");
  };

  const uploadButton = (
    <Button variant="primary" onClick={openUpload}>
      <UploadCloud aria-hidden="true" className="h-4 w-4" />
      <span>Tải Lên</span>
    </Button>
  );

  const renderMeetings = (): React.ReactNode => {
    if (isLoading) return <PageSpinner />;

    if (meetingsQuery.isError) {
      return (
        <Alert
          action={
            <Button size="sm" onClick={() => void meetingsQuery.refetch()}>
              Thử Lại
            </Button>
          }
        >
          {getErrorMessage(meetingsQuery.error, "Không thể tải danh sách cuộc họp.")}
        </Alert>
      );
    }

    if (filteredMeetings.length === 0 && meetings.length > 0 && isFiltering) {
      return (
        <EmptyState
          icon={Search}
          title="Không tìm thấy cuộc họp phù hợp"
          action={<Button onClick={clearFilters}>Xóa bộ lọc</Button>}
        />
      );
    }

    if (filteredMeetings.length === 0) {
      return <EmptyState icon={FileAudio} title="Chưa có cuộc họp" action={uploadButton} />;
    }

    return (
      <Card padded={false} className="overflow-hidden">
        <ul className="divide-y divide-line">
          {filteredMeetings.map((meeting) => (
            <MeetingRow key={meeting.id} meeting={meeting} />
          ))}
        </ul>
      </Card>
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        leading={
          <ProjectSelector
            selectedProjectId={selectedProjectId}
            onSelectProject={(id, project) => {
              setSelectedProjectId(id);
              setSelectedProject(project);
            }}
          />
        }
        title={selectedProject ? selectedProject.name : "Tất Cả Cuộc Họp"}
        meta={
          selectedProject?.description && (
            <p className="mt-0.5 text-sm text-ink-muted">{selectedProject.description}</p>
          )
        }
        actions={uploadButton}
      />

      {activeProcessingMeeting && <ProcessingBanner meeting={activeProcessingMeeting} />}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="w-full max-w-sm flex-1">
          <Input
            type="text"
            leadingIcon={Search}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Tìm theo tiêu đề"
          />
        </div>
        <SegmentedControl
          semantics="toggle"
          items={STATUS_FILTERS}
          value={statusFilter}
          onChange={setStatusFilter}
        />
      </div>

      {renderMeetings()}

      {isUploadOpen && (
        <UploadMeetingModal projectId={selectedProjectId} onClose={() => setIsUploadOpen(false)} />
      )}
    </div>
  );
}
