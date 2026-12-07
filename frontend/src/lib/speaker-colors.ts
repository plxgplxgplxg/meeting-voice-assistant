/** Tailwind classes of one speaker colour; every class is written out so the compiler keeps it. */
export interface SpeakerTone {
  /** Small round marker next to a name. */
  dot: string;
  /** Solid fill with readable text, for blocks on the timeline and numbered avatars. */
  solid: string;
  /** Soft chip for legends. */
  chip: string;
}

const TONES: readonly SpeakerTone[] = [
  { dot: "bg-blue-500", solid: "bg-blue-500 text-white", chip: "bg-blue-50 text-blue-700" },
  { dot: "bg-emerald-500", solid: "bg-emerald-500 text-white", chip: "bg-emerald-50 text-emerald-700" },
  { dot: "bg-violet-500", solid: "bg-violet-500 text-white", chip: "bg-violet-50 text-violet-700" },
  { dot: "bg-amber-500", solid: "bg-amber-500 text-white", chip: "bg-amber-50 text-amber-700" },
  { dot: "bg-rose-500", solid: "bg-rose-500 text-white", chip: "bg-rose-50 text-rose-700" },
  { dot: "bg-cyan-600", solid: "bg-cyan-600 text-white", chip: "bg-cyan-50 text-cyan-700" },
];

/**
 * Give every speaker a colour that stays the same in the transcript, the timeline and the details tab.
 *
 * Colours follow the order in which speakers first speak, so renaming a speaker never changes it
 * as long as the order of turns is the same.
 *
 * @param segments - Transcript fragments in chronological order.
 * @returns The colour of each speaker label.
 */
export function buildSpeakerTones(segments: readonly { speaker_label: string }[]): Map<string, SpeakerTone> {
  const tones = new Map<string, SpeakerTone>();
  for (const { speaker_label: label } of segments) {
    if (!tones.has(label)) tones.set(label, TONES[tones.size % TONES.length]);
  }
  return tones;
}

/** Colour used for a label that is not part of the transcript (a stale reference). */
export const FALLBACK_TONE: SpeakerTone = TONES[0];
