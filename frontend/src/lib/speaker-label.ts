/**
 * Turn a diarisation label into the name shown to people.
 *
 * ASR labels such as ``SPEAKER_00`` are zero-based and machine-like; viewers see "Người nói 1".
 * Names the user has set (any text that is not a raw label) pass through unchanged. The stored
 * label is never rewritten, so renaming and search by speaker keep using the raw value.
 *
 * @param label - Speaker label as stored on the transcript segment.
 * @returns The label to display.
 */
export function displaySpeaker(label: string): string {
  const match = /^SPEAKER_(\d+)$/i.exec(label.trim());
  return match ? `Người nói ${Number(match[1]) + 1}` : label;
}
