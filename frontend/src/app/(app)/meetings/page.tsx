"use client";

import React, { Suspense, useCallback, useMemo, useState } from "react";
import Link from "next/link";
import { FileAudio, FolderPlus, Search, Trash2, UploadCloud, X } from "lucide-react";
import { MeetingListSkeleton } from "@/components/dashboard/MeetingListSkeleton";
import { MeetingRow } from "@/components/dashboard/MeetingRow";
import { Pagination } from "@/components/dashboard/Pagination";
import { ProcessingBanner } from "@/components/dashboard/ProcessingBanner";
import { UploadMeetingModal } from "@/components/dashboard/UploadMeetingModal";
import { AddToProjectModal } from "@/components/project/AddToProjectModal";
import { ProjectSelector } from "@/components/project/ProjectSelector";
import { LibraryTabs } from "@/components/trash/LibraryTabs";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Field";
import { PageHeader } from "@/components/ui/PageHeader";
import { UndoToast } from "@/components/ui/UndoToast";
import { SegmentedControl, type Segment } from "@/components/ui/SegmentedControl";
import { useMeetingListParams } from "@/hooks/useMeetingListParams";
import { useMeetingProgressStream } from "@/hooks/useMeetingProgressStream";
import { useMeetings } from "@/hooks/useMeetings";
import { useTrashMeetings } from "@/hooks/useMeetingTrash";
import { useI18n } from "@/lib/i18n/I18nProvider";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  buildListPage,
  MEETING_PHASES,
  type SortKey,
  type StatusFilter,
} from "@/lib/meeting-list";
import { isProcessingStatus } from "@/lib/meeting-status";
import type { Meeting, Project } from "@/types/api";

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
  const { params, update } = useMeetingListParams();
  const meetingsQuery = useMeetings(selectedProjectId, params.phase, params.tag);
  const { t, locale } = useI18n();
  const phases = locale === "vi"
    ? ["Bản nháp", "Đã lên lịch", "Đang họp", "Đang xử lý", "Đã xong", "Lỗi", "Đã hủy"]
    : ["Draft", "Scheduled", "Live", "Processing", "Ready", "Failed", "Cancelled"];
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set());
  const [trashed, setTrashed] = useState<{ ids: string[]; message: string } | null>(null);
  const [isAddToProjectOpen, setIsAddToProjectOpen] = useState(false);
  const [trashError, setTrashError] = useState<string | null>(null);
  const { trash, restore } = useTrashMeetings();

  const meetings = useMemo(() => meetingsQuery.data ?? [], [meetingsQuery.data]);
  const isLoading = isAuthLoading || meetingsQuery.isLoading;

  const listPage = useMemo(() => buildListPage(meetings, params), [meetings, params]);
  const activeProcessingMeeting = useMemo(
    () => meetings.find((meeting) => isProcessingStatus(meeting.status)),
    [meetings]
  );
  useMeetingProgressStream(activeProcessingMeeting !== undefined);
  const isFiltering = params.query !== "" || params.status !== "all" || !!params.phase || !!params.tag;

  const selectedIds = useMemo(
    () => meetings.filter((meeting) => selected.has(meeting.id)).map((meeting) => meeting.id),
    [meetings, selected]
  );

  const toggleSelect = useCallback((meetingId: string): void => {
    setSelected((current) => {
      const next = new Set(current);
      if (!next.delete(meetingId)) next.add(meetingId);
      return next;
    });
  }, []);

  const moveToTrash = useCallback(
    (ids: string[]): void => {
      setTrashError(null);
      trash.mutate(ids, {
        onSuccess: (result) => {
          setSelected(new Set());
          setTrashed({ ids, message: `Đã chuyển ${result.affected} cuộc họp vào thùng rác` });
        },
        onError: (cause: unknown) => setTrashError(getErrorMessage(cause, "Không thể chuyển vào thùng rác.")),
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [trash.mutate]
  );
  const trashOne = useCallback((meeting: Meeting): void => moveToTrash([meeting.id]), [moveToTrash]);

  const pageSelectable = listPage.items.filter((meeting) => meeting.my_permission === "manage");
  const pageFullySelected = pageSelectable.length > 0 && pageSelectable.every((meeting) => selected.has(meeting.id));
  const togglePage = (): void =>
    setSelected((current) => {
      const next = new Set(current);
      for (const meeting of pageSelectable) {
        if (pageFullySelected) next.delete(meeting.id);
        else next.add(meeting.id);
      }
      return next;
    });

  const openUpload = (): void => setIsUploadOpen(true);
  const clearFilters = (): void => update({ query: "", status: "all", phase: undefined, tag: undefined });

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
          {getErrorMessage(meetingsQuery.error, "Không thể tải danh sách cuộc họp.")}
        </Alert>
      );
    }

    if (listPage.total === 0 && meetings.length > 0 && isFiltering) {
      return (
        <EmptyState
          icon={Search}
          title="Không tìm thấy cuộc họp phù hợp"
          action={<Button onClick={clearFilters}>Xóa bộ lọc</Button>}
        />
      );
    }

    if (listPage.total === 0) {
      return <EmptyState icon={FileAudio} title="Chưa có cuộc họp" action={uploadButton} />;
    }

    return (
      <div className="space-y-4">
        {listPage.invalidPage && (
          <Alert tone="info">Số trang không hợp lệ, đã chuyển tới trang hợp lệ gần nhất.</Alert>
        )}
        <Card padded={false} className="overflow-hidden">
          {pageSelectable.length > 0 && (
            <div className="flex flex-wrap items-center gap-3 border-b border-line bg-surface/60 py-2.5 pl-[18px] pr-4">
              <label className="flex cursor-pointer items-center gap-3 text-[13px] text-ink-soft">
                <input
                  type="checkbox"
                  checked={pageFullySelected}
                  onChange={togglePage}
                  aria-label="Chọn tất cả cuộc họp trên trang"
                  className="h-4 w-4 cursor-pointer rounded border-line-strong accent-brand"
                />
                {selectedIds.length > 0 ? `Đã chọn ${selectedIds.length}` : "Chọn tất cả"}
              </label>
              {selectedIds.length > 0 && (
                <div className="ml-auto flex items-center gap-2">
                  <Button size="sm" variant="ghost" onClick={() => setSelected(new Set())}>
                    Bỏ chọn
                  </Button>
                  <Button size="sm" onClick={() => setIsAddToProjectOpen(true)}>
                    <FolderPlus aria-hidden="true" className="h-3.5 w-3.5" />
                    Thêm vào dự án
                  </Button>
                  <Button
                    size="sm"
                    variant="danger-outline"
                    loading={trash.isPending}
                    onClick={() => moveToTrash(selectedIds)}
                  >
                    <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
                    Chuyển vào thùng rác
                  </Button>
                </div>
              )}
            </div>
          )}
          <ul className="divide-y divide-line">
            {listPage.items.map((meeting) => (
              <MeetingRow
                key={meeting.id}
                meeting={meeting}
                selected={selected.has(meeting.id)}
                onToggleSelect={toggleSelect}
                onTrash={trashOne}
              />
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
        title={selectedProject ? selectedProject.name : t("nav_meetings")}
        meta={
          selectedProject?.description && (
            <p className="mt-0.5 text-sm text-ink-muted">{selectedProject.description}</p>
          )
        }
        actions={<div className="flex flex-wrap gap-2">
          <Link href="/home?new=1" className="self-center rounded-xl border border-line px-3 py-2 text-sm">
            {t("new_meeting")}
          </Link>
          {uploadButton}
        </div>}
      />

      <LibraryTabs active="meetings" />

      {trashError && <Alert>{trashError}</Alert>}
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
            <select aria-label={t("status")} value={params.phase ?? ""} className={SELECT_CLASS}
              onChange={(event) => update({ phase: (event.target.value || undefined) as Meeting["phase"] })}>
              <option value="">{locale === "vi" ? "Mọi giai đoạn" : "All phases"}</option>
              {MEETING_PHASES.map((phase, index) => <option value={phase} key={phase}>{phases[index]}</option>)}
            </select>
            <form onSubmit={(event) => {
              event.preventDefault();
              const tag = String(new FormData(event.currentTarget).get("tag") ?? "").trim();
              update({ tag: tag || undefined });
            }}>
              <Input key={params.tag ?? ""} name="tag" aria-label={t("tags")} placeholder="#tag" defaultValue={params.tag} maxLength={60} />
            </form>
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

      {isAddToProjectOpen && (
        <AddToProjectModal
          meetingIds={selectedIds}
          onClose={() => setIsAddToProjectOpen(false)}
          onAdded={(projectName, count) => {
            setIsAddToProjectOpen(false);
            setSelected(new Set());
            setTrashed({ ids: [], message: `Đã thêm ${count} cuộc họp vào dự án ${projectName}` });
          }}
        />
      )}

      {trashed && (
        <UndoToast
          message={trashed.message}
          isUndoing={restore.isPending}
          onUndo={trashed.ids.length === 0 ? undefined : () =>
            restore.mutate(trashed.ids, {
              onSuccess: () => setTrashed(null),
              onError: (cause: unknown) => {
                setTrashed(null);
                setTrashError(getErrorMessage(cause, "Không thể hoàn tác."));
              },
            })
          }
          onDismiss={() => setTrashed(null)}
        />
      )}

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
