import type {
  DeleteSegmentsResult,
  RenameSpeakerResult,
  TranscriptSegment,
  TranscriptSegmentUpdateResult,
} from "@/types/api";
import { fetchApi } from "./client";

/**
 * Fetch all transcript segments of a meeting in chronological order.
 *
 * @param meetingId - Meeting identifier.
 * @returns Transcript segments.
 */
export function getTranscript(meetingId: string): Promise<TranscriptSegment[]> {
  return fetchApi<TranscriptSegment[]>(`/meetings/${meetingId}/transcript`);
}

/**
 * Replace the text of one segment.
 *
 * @param meetingId - Meeting identifier.
 * @param segmentId - Segment identifier.
 * @param content - New text.
 * @param expectedRevision - Transcript revision the edit is based on; a stale value is rejected with 409.
 * @returns The updated segment and the transcript revision after the edit.
 */
export function updateTranscriptSegment(
  meetingId: string,
  segmentId: string,
  content: string,
  expectedRevision?: number
): Promise<TranscriptSegmentUpdateResult> {
  return fetchApi<TranscriptSegmentUpdateResult>(
    `/meetings/${meetingId}/transcript/segments/${segmentId}`,
    {
      method: "PATCH",
      body: JSON.stringify({ content, expected_revision: expectedRevision }),
    }
  );
}

/**
 * Rename a speaker across the whole transcript.
 *
 * @param meetingId - Meeting identifier.
 * @param oldLabel - Current speaker label.
 * @param newLabel - New speaker label.
 * @param expectedRevision - Transcript revision the edit is based on; a stale value is rejected with 409.
 * @param speakerId - Identity of the one speaker to rename; omitted, every speaker named ``oldLabel`` is renamed.
 * @returns Number of affected segments, the stored label and the new revision.
 */
export function renameSpeaker(
  meetingId: string,
  oldLabel: string,
  newLabel: string,
  expectedRevision?: number,
  speakerId?: string
): Promise<RenameSpeakerResult> {
  return fetchApi<RenameSpeakerResult>(`/meetings/${meetingId}/transcript/rename-speaker`, {
    method: "POST",
    body: JSON.stringify({
      old_speaker_label: oldLabel,
      new_speaker_label: newLabel,
      speaker_id: speakerId,
      expected_revision: expectedRevision,
    }),
  });
}

/**
 * Delete segments from the transcript.
 *
 * @param meetingId - Meeting identifier.
 * @param segmentIds - Identifiers of the segments to remove.
 * @param expectedRevision - Transcript revision the edit is based on; a stale value is rejected with 409.
 * @returns Number of deleted segments and the new revision.
 */
export function deleteTranscriptSegments(
  meetingId: string,
  segmentIds: string[],
  expectedRevision?: number
): Promise<DeleteSegmentsResult> {
  return fetchApi<DeleteSegmentsResult>(`/meetings/${meetingId}/transcript/delete-segments`, {
    method: "POST",
    body: JSON.stringify({
      segment_ids: segmentIds,
      expected_revision: expectedRevision,
    }),
  });
}
