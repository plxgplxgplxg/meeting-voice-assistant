import type {
  AudioStreamUrl,
  AudioUploadResult,
  DeletedMeeting,
  ExportFormat,
  Meeting,
  MeetingBatchResult,
  MeetingShareLink,
  SharePermission,
} from "@/types/api";
import { downloadFile, fetchApi } from "./client";

/**
 * List the meetings visible to the signed-in user.
 *
 * @returns Meetings sorted by the backend.
 */
export function listMeetings(filters: { projectId?: string; phase?: string; tag?: string } = {}): Promise<Meeting[]> {
  const params = new URLSearchParams();
  if (filters.projectId) params.set("project_id", filters.projectId);
  if (filters.phase) params.set("phase", filters.phase);
  if (filters.tag) params.set("tag", filters.tag);
  return fetchApi<Meeting[]>(`/meetings${params.size ? "?" + params : ""}`);
}

/**
 * Fetch one meeting. The share token, when set, is appended by the client.
 *
 * @param meetingId - Meeting identifier.
 * @returns Meeting detail including processing status.
 */
export function getMeeting(meetingId: string): Promise<Meeting> {
  return fetchApi<Meeting>(`/meetings/${meetingId}`);
}

/**
 * Create an empty meeting owned by the signed-in user.
 *
 * @param title - Meeting title.
 * @returns The created meeting in draft status.
 */
export function createMeeting(title: string): Promise<Meeting> {
  return fetchApi<Meeting>("/meetings", {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

/**
 * Upload a recording to an existing meeting and queue processing.
 *
 * @param meetingId - Meeting identifier.
 * @param file - Audio file or recorded blob.
 * @param fileName - Optional file name, required for plain blobs.
 * @returns Upload summary with the new meeting status.
 */
export function uploadMeetingAudio(
  meetingId: string,
  file: Blob,
  fileName?: string
): Promise<AudioUploadResult> {
  const formData = new FormData();
  if (fileName) {
    formData.append("file", file, fileName);
  } else {
    formData.append("file", file);
  }
  return fetchApi<AudioUploadResult>(`/meetings/${meetingId}/audio`, {
    method: "POST",
    body: formData,
  });
}

/**
 * Create a meeting and upload its audio in one request.
 *
 * @param title - Meeting title.
 * @param file - Audio file to process.
 * @param projectId - Optional project to attach the meeting to.
 * @returns Upload summary containing the new meeting identifier.
 */
export function uploadNewMeeting(title: string, file: File, projectId: string | null): Promise<AudioUploadResult> {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);
  if (projectId) formData.append("project_id", projectId);
  return fetchApi<AudioUploadResult>("/audio/upload", { method: "POST", body: formData });
}

/**
 * Restart processing of a failed meeting.
 *
 * @param meetingId - Meeting identifier.
 * @returns Upload summary with the new meeting status.
 */
export function reprocessMeeting(meetingId: string): Promise<AudioUploadResult> {
  return fetchApi<AudioUploadResult>(`/meetings/${meetingId}/reprocess`, {
    method: "POST",
  });
}

/**
 * Request a short-lived signed URL for the audio element.
 *
 * @param meetingId - Meeting identifier.
 * @returns Signed path and its expiry timestamp.
 */
export function getAudioStreamUrl(meetingId: string): Promise<AudioStreamUrl> {
  return fetchApi<AudioStreamUrl>(`/meetings/${meetingId}/audio/stream-url`);
}

/**
 * Issue a new share link for a meeting (creator only). Every call creates an
 * independent link, so a viewer link stays read-only after an editor link is issued.
 *
 * @param meetingId - Meeting identifier.
 * @param permission - Access level granted to link holders.
 * @returns Share token and path; the token cannot be retrieved again.
 */
export function createShareLink(
  meetingId: string,
  permission: SharePermission = "viewer"
): Promise<MeetingShareLink> {
  return fetchApi<MeetingShareLink>(
    `/meetings/${meetingId}/share?permission=${permission}`,
    { method: "POST" }
  );
}

/**
 * Download a meeting export through the browser.
 *
 * @param meetingId - Meeting identifier.
 * @param format - Export format.
 * @param fallbackFilename - File name used when the response has none.
 */
export function downloadMeetingExport(
  meetingId: string,
  format: ExportFormat,
  fallbackFilename: string
): Promise<void> {
  return downloadFile(`/meetings/${meetingId}/exports/${format}`, fallbackFilename);
}

/**
 * Load the formats allowed for this meeting by its owner's plan.
 *
 * @param meetingId - Meeting identifier.
 * @returns Format identifiers available to an authorized viewer.
 */
export function listMeetingExportFormats(meetingId: string): Promise<string[]> {
  return fetchApi<string[]>(`/meetings/${meetingId}/export-formats`);
}

/** The API accepts at most this many identifiers per request. */
const MAX_IDS_PER_REQUEST = 200;

async function postMeetingIds(
  action: "trash" | "restore" | "purge",
  meetingIds: readonly string[]
): Promise<MeetingBatchResult> {
  let affected = 0;
  for (let start = 0; start < meetingIds.length; start += MAX_IDS_PER_REQUEST) {
    const result = await fetchApi<MeetingBatchResult>(`/meetings/${action}`, {
      method: "POST",
      body: JSON.stringify({ meeting_ids: meetingIds.slice(start, start + MAX_IDS_PER_REQUEST) }),
    });
    affected += result.affected;
  }
  return { affected };
}

/**
 * Move meetings to the trash; they can be restored for 30 days.
 *
 * @param meetingIds - Meetings to move (creator only; other ids are skipped).
 * @returns How many meetings were moved.
 */
export function trashMeetings(meetingIds: readonly string[]): Promise<MeetingBatchResult> {
  return postMeetingIds("trash", meetingIds);
}

/**
 * Bring meetings back from the trash.
 *
 * @param meetingIds - Meetings to restore.
 * @returns How many meetings were restored.
 */
export function restoreMeetings(meetingIds: readonly string[]): Promise<MeetingBatchResult> {
  return postMeetingIds("restore", meetingIds);
}

/**
 * Delete trashed meetings for good, with their recordings and generated files.
 *
 * @param meetingIds - Meetings to delete; they must already be in the trash.
 * @returns How many meetings were deleted.
 */
export function purgeMeetings(meetingIds: readonly string[]): Promise<MeetingBatchResult> {
  return postMeetingIds("purge", meetingIds);
}

/** @returns The user's meetings in the trash that can still be restored. */
export function listDeletedMeetings(): Promise<DeletedMeeting[]> {
  return fetchApi<DeletedMeeting[]>("/meetings/deleted");
}
