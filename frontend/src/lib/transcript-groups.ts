/** The fields needed to group adjacent transcript fragments without changing them. */
export interface GroupableSegment {
  id: string;
  speaker_label: string;
  start_time: number;
  end_time: number;
  content: string;
}

/** A readable turn retaining its original, separately editable fragments. */
export interface TranscriptGroup<T extends GroupableSegment> {
  segments: T[];
  speaker: string;
  start: number;
  end: number;
  length: number;
}

/**
 * Group consecutive fragments from an identified speaker into readable turns.
 *
 * The original IDs and times remain intact. A speaker change, a pause over two seconds,
 * or a length limit starts a new group; unknown speakers are kept separate.
 *
 * @param segments - Transcript fragments in their existing chronological order.
 * @returns Display groups containing the original fragments in the same order.
 */
export function groupTranscriptSegments<T extends GroupableSegment>(
  segments: readonly T[]
): TranscriptGroup<T>[] {
  const groups: TranscriptGroup<T>[] = [];
  const maxGapSeconds = 2;
  const maxDurationSeconds = 45;
  const maxCharacters = 650;

  for (const segment of segments) {
    const current = groups.at(-1);
    const speaker = segment.speaker_label.trim();
    const identified = speaker !== "" && !/^(unknown|unknown speaker|người nói không xác định)$/i.test(speaker);
    const gap = current ? segment.start_time - current.end : Infinity;
    const canJoin = current && identified && current.speaker === segment.speaker_label
      && gap >= -0.5 && gap <= maxGapSeconds
      && Math.max(current.end, segment.end_time) - current.start <= maxDurationSeconds
      && current.length + 1 + segment.content.length <= maxCharacters;

    if (canJoin) {
      current.segments.push(segment);
      current.end = Math.max(current.end, segment.end_time);
      current.length += 1 + segment.content.length;
    } else {
      groups.push({
        segments: [segment],
        speaker: segment.speaker_label,
        start: segment.start_time,
        end: segment.end_time,
        length: segment.content.length,
      });
    }
  }
  return groups;
}
