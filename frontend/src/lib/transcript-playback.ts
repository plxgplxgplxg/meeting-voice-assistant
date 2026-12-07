/** The fields of a transcript fragment needed to follow audio playback. */
export interface PlayableSegment {
  start_time: number;
  end_time: number;
}

/**
 * Find the fragment being spoken at a playback position.
 *
 * Between two fragments (a pause) the previous one stays current, so the highlight does not
 * flicker off while the speaker takes a breath. Before the first fragment starts, or while the
 * position is still zero, nothing is current.
 *
 * @param segments - Fragments sorted by ``start_time``.
 * @param time - Playback position in seconds.
 * @returns The current fragment, or ``null`` when playback has not reached the first one.
 */
export function findPlayingSegment<T extends PlayableSegment>(
  segments: readonly T[],
  time: number
): T | null {
  if (segments.length === 0 || !(time > 0)) return null;

  let low = 0;
  let high = segments.length - 1;
  let found = -1;
  while (low <= high) {
    const middle = (low + high) >> 1;
    if (segments[middle].start_time <= time) {
      found = middle;
      low = middle + 1;
    } else {
      high = middle - 1;
    }
  }
  return found === -1 ? null : segments[found];
}

/**
 * Split a fragment into sentences without losing a single character.
 *
 * A sentence ends at ``.``, ``!``, ``?`` or ``…`` followed by whitespace or the end of the text,
 * so decimals such as ``3.5`` stay in one piece. Joining the result gives back the input.
 *
 * @param text - The fragment text.
 * @returns The sentences, each keeping its trailing whitespace; the text itself when it is empty.
 */
export function splitSentences(text: string): string[] {
  const parts = text.match(/[\s\S]+?(?:[.!?…]+(?=\s|$)|$)\s*/g);
  return parts && parts.length > 0 ? parts : [text];
}

/**
 * Pick the sentence being spoken, assuming the speaking rate is uniform across the fragment.
 *
 * @param sentences - The sentences of one fragment, from {@link splitSentences}.
 * @param progress - How far playback is inside the fragment, from 0 to 1 (clamped).
 * @returns Index of the current sentence.
 */
export function activeSentenceIndex(sentences: readonly string[], progress: number): number {
  const total = sentences.reduce((sum, sentence) => sum + sentence.length, 0);
  if (sentences.length <= 1 || total === 0) return 0;

  const target = Math.min(Math.max(progress, 0), 1) * total;
  let passed = 0;
  for (let index = 0; index < sentences.length; index += 1) {
    passed += sentences[index].length;
    if (target < passed) return index;
  }
  return sentences.length - 1;
}

/**
 * How far playback is inside a fragment.
 *
 * @param segment - The fragment.
 * @param time - Playback position in seconds.
 * @returns A value from 0 (start) to 1 (end).
 */
export function segmentProgress(segment: PlayableSegment, time: number): number {
  const length = segment.end_time - segment.start_time;
  if (!(length > 0)) return 0;
  return Math.min(Math.max((time - segment.start_time) / length, 0), 1);
}
