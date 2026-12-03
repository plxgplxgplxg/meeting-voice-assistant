export type MeetingStatus =
  | "draft"
  | "recording"
  | "uploaded"
  | "transcribing"
  | "summarizing"
  | "indexing"
  | "ready"
  | "failed";

export type StatusTone = "success" | "warning" | "danger" | "neutral";

const PROCESSING_STATUSES: ReadonlySet<MeetingStatus> = new Set<MeetingStatus>([
  "uploaded",
  "transcribing",
  "summarizing",
  "indexing",
]);

const STATUS_LABELS: Record<MeetingStatus, string> = {
  draft: "Nháp",
  recording: "Đang Ghi Âm",
  uploaded: "Đang Chờ Xử Lý",
  transcribing: "Đang Phiên Âm",
  summarizing: "Đang Tóm Tắt",
  indexing: "Đang Lập Chỉ Mục",
  ready: "Đã Xong",
  failed: "Thất Bại",
};

const STATUS_TONES: Record<MeetingStatus, StatusTone> = {
  draft: "neutral",
  recording: "danger",
  uploaded: "warning",
  transcribing: "warning",
  summarizing: "warning",
  indexing: "warning",
  ready: "success",
  failed: "danger",
};

/**
 * Whether the backend is still working on a meeting.
 *
 * @param status - Meeting status reported by the API.
 * @returns True for every state between upload and ready/failed.
 */
export function isProcessingStatus(status: MeetingStatus): boolean {
  return PROCESSING_STATUSES.has(status);
}

/**
 * Short Vietnamese label for a meeting status.
 *
 * @param status - Meeting status reported by the API.
 * @returns Label for badges.
 */
export function statusLabel(status: MeetingStatus): string {
  return STATUS_LABELS[status] ?? status;
}

/**
 * Visual tone of a meeting status badge.
 *
 * @param status - Meeting status reported by the API.
 * @returns The tone; in-progress states are ``warning`` and should pulse (see {@link isProcessingStatus}).
 */
export function statusTone(status: MeetingStatus): StatusTone {
  return STATUS_TONES[status] ?? "neutral";
}
