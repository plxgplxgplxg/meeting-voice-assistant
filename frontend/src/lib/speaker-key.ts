/** A speaker as the UI addresses it: a stable identity and the name shown to people. */
export interface SpeakerRef {
  key: string;
  label: string;
}

interface SpeakerFields {
  speaker_label: string;
  speaker_id?: string;
}

/**
 * Identity of the voice behind a segment.
 *
 * Two speakers may carry the same display name, so grouping, colours and renaming must use this
 * key instead of the label. Segments without an id (older cached data, live drafts) fall back to
 * the label.
 *
 * @param segment - Any object carrying the speaker fields of a transcript segment.
 * @returns The speaker identity.
 */
export function speakerKey(segment: SpeakerFields): string {
  return segment.speaker_id || segment.speaker_label;
}

/**
 * Pair a segment's speaker identity with its display name.
 *
 * @param segment - Any object carrying the speaker fields of a transcript segment.
 * @returns The speaker reference.
 */
export function speakerRef(segment: SpeakerFields): SpeakerRef {
  return { key: speakerKey(segment), label: segment.speaker_label };
}
