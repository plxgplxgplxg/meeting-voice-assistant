"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  deleteTranscriptSegments,
  renameSpeaker,
  updateTranscriptSegment,
} from "@/lib/api/transcript";
import { queryKeys } from "@/lib/query-keys";
import { speakerKey } from "@/lib/speaker-key";
import { useShareToken } from "@/lib/share-token";
import { explainConflict, withRevision } from "@/lib/transcript-revision";
import type { Meeting, TranscriptSegment } from "@/types/api";

interface TranscriptSnapshot {
  previous: TranscriptSegment[] | undefined;
}

interface UpdateSegmentInput {
  segmentId: string;
  content: string;
}

interface RenameSpeakerInput {
  /** Identity of the speaker to rename, from ``speakerKey``. */
  speakerKey: string;
  oldLabel: string;
  newLabel: string;
}

/**
 * Transcript edits applied optimistically to the cached transcript.
 *
 * Each mutation patches the cache immediately, restores the previous snapshot
 * when the request fails, and refetches the transcript and meeting afterwards
 * (editing can mark the summary outdated).
 *
 * Every request carries the transcript revision the edit is based on. When another
 * tab or user changed the transcript first, the server answers 409, the edit is rolled
 * back and the error explains that the transcript was reloaded.
 *
 * @param meetingId - Meeting identifier.
 * @returns Mutations to update a segment, rename a speaker and delete segments.
 */
export function useTranscriptOperations(meetingId: string) {
  const queryClient = useQueryClient();
  const shareToken = useShareToken();
  const transcriptKey = queryKeys.transcript(meetingId, shareToken);
  const meetingKey = queryKeys.meeting(meetingId, shareToken);

  const guarded = async <T extends { transcript_revision: number }>(
    send: (expectedRevision: number | undefined) => Promise<T>
  ): Promise<T> => {
    const expected = queryClient.getQueryData<Meeting>(meetingKey)?.transcript_revision;
    try {
      const result = await send(expected);
      queryClient.setQueryData<Meeting>(meetingKey, (meeting) =>
        withRevision(meeting, result.transcript_revision)
      );
      return result;
    } catch (error: unknown) {
      throw explainConflict(error);
    }
  };

  const applyOptimistic = async (
    update: (segments: TranscriptSegment[]) => TranscriptSegment[]
  ): Promise<TranscriptSnapshot> => {
    await queryClient.cancelQueries({ queryKey: transcriptKey });
    const previous = queryClient.getQueryData<TranscriptSegment[]>(transcriptKey);
    queryClient.setQueryData<TranscriptSegment[]>(transcriptKey, (current) =>
      current ? update(current) : current
    );
    return { previous };
  };

  const rollback = (snapshot: TranscriptSnapshot | undefined): void => {
    if (snapshot?.previous) {
      queryClient.setQueryData(transcriptKey, snapshot.previous);
    }
  };

  const refresh = async (): Promise<void> => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: transcriptKey }),
      queryClient.invalidateQueries({ queryKey: meetingKey }),
    ]);
  };

  const updateSegment = useMutation({
    networkMode: "always",
    mutationFn: ({ segmentId, content }: UpdateSegmentInput) =>
      guarded((revision) =>
        updateTranscriptSegment(meetingId, segmentId, content, revision)
      ),
    onMutate: ({ segmentId, content }) =>
      applyOptimistic((segments) =>
        segments.map((segment) =>
          segment.id === segmentId ? { ...segment, content } : segment
        )
      ),
    onError: (_error, _input, snapshot) => rollback(snapshot),
    onSettled: refresh,
  });

  const renameSpeakerLabel = useMutation({
    networkMode: "always",
    mutationFn: ({ speakerKey: key, oldLabel, newLabel }: RenameSpeakerInput) =>
      guarded((revision) => renameSpeaker(meetingId, oldLabel, newLabel, revision, key)),
    onMutate: ({ speakerKey: key, newLabel }) =>
      applyOptimistic((segments) =>
        segments.map((segment) =>
          speakerKey(segment) === key
            ? { ...segment, speaker_label: newLabel }
            : segment
        )
      ),
    onError: (_error, _input, snapshot) => rollback(snapshot),
    onSettled: refresh,
  });

  const deleteSegments = useMutation({
    networkMode: "always",
    mutationFn: (segmentIds: string[]) =>
      guarded((revision) => deleteTranscriptSegments(meetingId, segmentIds, revision)),
    onMutate: (segmentIds) =>
      applyOptimistic((segments) =>
        segments.filter((segment) => !segmentIds.includes(segment.id))
      ),
    onError: (_error, _ids, snapshot) => rollback(snapshot),
    onSettled: refresh,
  });

  return { updateSegment, renameSpeakerLabel, deleteSegments };
}
