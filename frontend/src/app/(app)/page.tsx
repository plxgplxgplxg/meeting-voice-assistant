"use client";

import React, { Suspense, useMemo, useState } from "react";
import { FileAudio, Search, UploadCloud, X } from "lucide-react";
import { MeetingListSkeleton } from "@/components/dashboard/MeetingListSkeleton";
import { MeetingRow } from "@/components/dashboard/MeetingRow";
import { Pagination } from "@/components/dashboard/Pagination";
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
import { useMeetingListParams } from "@/hooks/useMeetingListParams";
import { useMeetingProgressStream } from "@/hooks/useMeetingProgressStream";
import { useMeetings } from "@/hooks/useMeetings";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  PAGE_SIZES,
  buildListPage,
  type SortKey,
  type StatusFilter,
} from "@/lib/meeting-list";
import { isProcessingStatus } from "@/lib/meeting-status";
import type { Project } from "@/types/api";

const STATUS_FILTERS: readonly Segment<StatusFilter>[] = [
  { key: "all", label: "Tất Cả" },
  { key: "ready", label: "Đã Xong" },
  { key: "processing", label: "Đang Xử Lý" },
];

const SORT_LABELS: Record<SortKey, string> = {
  newest: "Mới nhất",
  oldest: "Cũ nhất",
  title: "Tên A-Z",
  duration: "Thời lượng",
};

const STATUS_LABELS: Record<StatusFilter, string> = {
  all: "Tất Cả",
  ready: "Đã Xong",
  processing: "Đang Xử Lý",
};

const SELECT_CLASS =
  "h-10 rounded-xl border border-black/10 bg-white px-3 text-[13px] text-ink outline-none focus:border-ink/60 focus:ring-4 focus:ring-black/5";

/**
 * Meeting dashboard: search, status filter, sort and paging, all kept in the URL.
 *
 * @returns The page wrapped in a Suspense boundary required by ``useSearchParams``.
 */
export default function MeetingsDashboardPage() {
  return (
    <Suspense fallback={<MeetingListSkeleton />}>
      <MeetingsDashboard />
    </Suspense>
  );
}

function MeetingsDashboard() {
  const { isLoading: isAuthLoading } = useAuth();
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const meetingsQuery = useMeetings(selectedProjectId);
  const { params, update } = useMeetingListParams();
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  const meetings = useMemo(() => meetingsQuery.data ?? [], [meetingsQuery.data]);
  const isLoading = isAuthLoading || meetingsQuery.isLoading;

  const listPage = useMemo(() => buildListPage(meetings, params), [meetings, params]);
  const activeProcessingMeeting = useMemo(
    () => meetings.find((meeting) => isProcessingStatus(meeting.status)),
    [meetings]
  );
  useMeetingProgressStream(activeProcessingMeeting !== undefined);
  const isFiltering = params.query !== "" || params.status !== "all";

  const openUpload = (): void => setIsUploadOpen(true);
  const clearFilters = (): void => update({ query: "", status: "all" });

  const uploadButton = (
    <Button variant="primary" onClick={openUpload}>
      <UploadCloud aria-hidden="true" className="h-4 w-4" />
      <span>Tải Lên</span>
    </Button>
  );

  const renderMeetings = (): React.ReactNode => {
    if (isLoading) return <MeetingListSkeleton />;

    if (meetingsQuery.isError) {
      return (
        <Alert
          action={
            <Button size="sm" onClick={() => void meetingsQuery.refetch()}>
              Thử Lại
            </Button>
          }
        >
          {getErrorMessage(meetingsQuery.error, "Không thể tải danh sách bản ghi.")}
        </Alert>
      );
    }

    if (listPage.total === 0 && meetings.length > 0 && isFiltering) {
      return (
        <EmptyState
          icon={Search}
          title="Không tìm thấy bản ghi phù hợp"
          action={<Button onClick={clearFilters}>Xóa bộ lọc</Button>}
        />
      );
    }

    if (listPage.total === 0) {
      return <EmptyState icon={FileAudio} title="Chưa có bản ghi" action={uploadButton} />;
    }

    return (
      <div className="space-y-4">
        {listPage.invalidPage && (
          <Alert tone="info">Số trang không hợp lệ, đã chuyển tới trang hợp lệ gần nhất.</Alert>
        )}
        <Card padded={false} className="overflow-hidden">
          <ul className="divide-y divide-line">
            {listPage.items.map((meeting) => (
              <MeetingRow key={meeting.id} meeting={meeting} />
            ))}
          </ul>
        </Card>
        {listPage.pageCount > 1 && (
          <Pagination
            page={listPage.page}
            pageCount={listPage.pageCount}
            total={listPage.total}
            onPageChange={(page) => update({ page })}
          />
        )}
      </div>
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
              update({});
            }}
          />
        }
        title={selectedProject ? selectedProject.name : "Tất Cả Bản Ghi"}
        meta={
          selectedProject?.description && (
            <p className="mt-0.5 text-sm text-ink-muted">{selectedProject.description}</p>
          )
        }
        actions={uploadButton}
      />

      {activeProcessingMeeting && <ProcessingBanner meeting={activeProcessingMeeting} />}

      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="w-full max-w-sm flex-1">
            <Input
              type="text"
              leadingIcon={Search}
              aria-label="Tìm theo tiêu đề"
              value={params.query}
              onChange={(e) => update({ query: e.target.value }, { replace: true })}
              placeholder="Tìm theo tiêu đề"
            />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <SegmentedControl
              semantics="toggle"
              items={STATUS_FILTERS}
              value={params.status}
              onChange={(status) => update({ status })}
            />
            <select
              aria-label="Sắp xếp"
              className={SELECT_CLASS}
              value={params.sort}
              onChange={(e) => update({ sort: e.target.value as SortKey })}
            >
              {(Object.keys(SORT_LABELS) as SortKey[]).map((key) => (
                <option key={key} value={key}>
                  {SORT_LABELS[key]}
                </option>
              ))}
            </select>
            <select
              aria-label="Số mục mỗi trang"
              className={SELECT_CLASS}
              value={params.pageSize}
              onChange={(e) => update({ pageSize: Number(e.target.value) })}
            >
              {PAGE_SIZES.map((size) => (
                <option key={size} value={size}>
                  {size} / trang
                </option>
              ))}
            </select>
          </div>
        </div>

        {isFiltering && (
          <div className="flex flex-wrap items-center gap-2" aria-label="Bộ lọc đang dùng">
            {params.query && (
              <FilterChip label={`Từ khóa: ${params.query}`} onRemove={() => update({ query: "" })} />
            )}
            {params.status !== "all" && (
              <FilterChip label={`Trạng thái: ${STATUS_LABELS[params.status]}`} onRemove={() => update({ status: "all" })} />
            )}
            <Button size="sm" variant="ghost" onClick={clearFilters}>
              Xóa tất cả
            </Button>
          </div>
        )}
      </div>

      {renderMeetings()}

      {isUploadOpen && (
        <UploadMeetingModal projectId={selectedProjectId} onClose={() => setIsUploadOpen(false)} />
      )}
    </div>
  );
}

function FilterChip({ label, onRemove }: { label: string; onRemove: () => void }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-surface py-1 pl-3 pr-1 text-[13px] text-ink">
      {label}
      <button
        type="button"
        aria-label={`Bỏ bộ lọc ${label}`}
        onClick={onRemove}
        className="flex h-6 w-6 items-center justify-center rounded-full text-ink-muted hover:bg-black/5 hover:text-ink"
      >
        <X aria-hidden="true" className="h-3.5 w-3.5" />
      </button>
    </span>
  );
}
