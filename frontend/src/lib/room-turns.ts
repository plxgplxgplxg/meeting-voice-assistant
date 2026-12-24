import type { RecordingTurn } from "./api/meeting-centric";
import type { StreamSegment } from "./meeting-events";

export interface TurnLines {
  /** Turn the lines were recorded in; null for lines before the first known turn. */
  turn: RecordingTurn | null;
  lines: StreamSegment[];
}

/**
 * Split the room's draft lines by the recording turn they belong to.
 *
 * A line belongs to the last turn that had started when the line began. Turns without any line are
 * left out.
 *
 * @param lines - Draft lines in chronological order.
 * @param turns - Recording turns of the meeting, in any order.
 * @returns Groups in chronological order.
 */
export function groupLinesByTurn(lines: readonly StreamSegment[], turns: readonly RecordingTurn[]): TurnLines[] {
  const ordered = [...turns].sort((a, b) => a.audio_offset_start - b.audio_offset_start);
  const groups: TurnLines[] = [];
  for (const line of lines) {
    const turn = ordered.findLast((candidate) => candidate.audio_offset_start <= line.start) ?? null;
    const current = groups.at(-1);
    if (current && current.turn?.id === turn?.id) current.lines.push(line);
    else groups.push({ turn, lines: [line] });
  }
  return groups;
}
