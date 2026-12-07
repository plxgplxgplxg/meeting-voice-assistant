/**
 * Lowercase a string and strip Vietnamese diacritics so "Kế hoạch" matches "ke hoach".
 *
 * @param value - Text to normalise.
 * @returns Lowercase text without combining marks, with đ folded to d.
 */
export function foldText(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/đ/gi, "d")
    .toLowerCase();
}

/** A matched span of the original text, as half-open character offsets. */
export interface MatchRange {
  start: number;
  end: number;
}

/**
 * Find every occurrence of ``query`` in ``text`` ignoring case and diacritics.
 *
 * Offsets refer to the original ``text``. When folding changes the length of a character (rare
 * ligatures) the text is returned unmatched rather than highlighting wrong offsets.
 *
 * @param text - Text to search.
 * @param query - Raw user query; blank queries match nothing.
 * @returns Non-overlapping ranges in order of appearance.
 */
export function findMatches(text: string, query: string): MatchRange[] {
  const needle = foldText(query.trim());
  if (!needle) return [];
  const folded = Array.from(text, (char) => foldText(char));
  if (folded.some((piece) => piece.length !== 1)) return [];
  const haystack = folded.join("");
  const ranges: MatchRange[] = [];
  let from = 0;
  for (let at = haystack.indexOf(needle, from); at !== -1; at = haystack.indexOf(needle, from)) {
    ranges.push({ start: at, end: at + needle.length });
    from = at + needle.length;
  }
  return ranges;
}
