import type { Meeting, ProcessingProgress, ProgressStage } from "../types/api.ts";

/** What the stream of one user's meetings reports for a meeting that is being processed. */
export interface ProgressUpdate {
  meeting_id: string;
  status: Meeting["status"];
  summary_status: Meeting["summary_status"];
  index_status: Meeting["index_status"];
  progress: ProcessingProgress;
}

const STAGE_LABELS: Record<ProgressStage, string> = {
  queued: "Đang chờ xử lý",
  transcribing: "Đang phiên âm",
  finalizing: "Đang tóm tắt và lập chỉ mục",
};

/**
 * Vietnamese description of the current processing stage.
 *
 * @param progress - Progress reported by the backend.
 * @returns Label such as "Đang phiên âm".
 */
export function stageLabel(progress: ProcessingProgress): string {
  return STAGE_LABELS[progress.stage] ?? "Đang xử lý";
}

/**
 * Percent to show: a whole number kept inside 0 to 100.
 *
 * @param progress - Progress reported by the backend.
 * @returns The percentage.
 */
export function displayPercent(progress: ProcessingProgress): number {
  return Math.min(100, Math.max(0, Math.round(progress.percent)));
}

/**
 * Apply one progress update to a cached list of meetings.
 *
 * @param meetings - The cached list.
 * @param update - Update for one meeting.
 * @returns A new list with that meeting updated, or the same list when it is not in it or nothing changed.
 */
export function applyProgressUpdate(meetings: Meeting[], update: ProgressUpdate): Meeting[] {
  const index = meetings.findIndex((meeting) => meeting.id === update.meeting_id);
  if (index === -1) return meetings;
  const current = meetings[index];
  const unchanged =
    current.status === update.status &&
    current.summary_status === update.summary_status &&
    current.index_status === update.index_status &&
    current.progress?.percent === update.progress.percent &&
    current.progress?.stage === update.progress.stage;
  if (unchanged) return meetings;
  const next = meetings.slice();
  next[index] = {
    ...current,
    status: update.status,
    summary_status: update.summary_status,
    index_status: update.index_status,
    progress: update.progress,
  };
  return next;
}
