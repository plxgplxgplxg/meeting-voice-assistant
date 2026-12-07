import assert from "node:assert/strict";
import { test } from "node:test";
import { groupTranscriptSegments, type GroupableSegment } from "../src/lib/transcript-groups.ts";

function part(id: string, speaker: string, start: number, end: number, content = id): GroupableSegment {
  return { id, speaker_label: speaker, start_time: start, end_time: end, content };
}

test("groups only adjacent turns of the same speaker within two seconds without changing source IDs", () => {
  const segments = [part("a", "A", 0, 1), part("b", "A", 3, 4), part("c", "B", 4.1, 5),
    part("d", "A", 5.1, 6), part("e", "A", 8.01, 9)];
  const before = structuredClone(segments);
  const groups = groupTranscriptSegments(segments);
  assert.deepEqual(groups.map((group) => group.segments.map((item) => item.id)), [["a", "b"], ["c"], ["d"], ["e"]]);
  assert.deepEqual([groups[0].start, groups[0].end], [0, 4]);
  assert.deepEqual(segments, before);
});

test("does not merge unknown speakers, large overlaps, or unbounded turns", () => {
  const segments = [part("a", "", 0, 1), part("b", "", 1, 2), part("c", "A", 2, 4),
    part("d", "A", 3, 5), part("e", "A", 5, 50), part("f", "A", 50, 51, "x".repeat(651))];
  assert.deepEqual(groupTranscriptSegments(segments).map((group) => group.segments.length), [1, 1, 1, 1, 1, 1]);
});

test("two speakers sharing a name stay in separate turns and keep their own colour", async () => {
  const { buildSpeakerTones } = await import("../src/lib/speaker-colors.ts");
  const linhOne: GroupableSegment = { ...part("a", "Linh", 0, 1), speaker_id: "Speaker 1" };
  const linhTwo: GroupableSegment = { ...part("b", "Linh", 1.2, 2), speaker_id: "Speaker 2" };
  const groups = groupTranscriptSegments([linhOne, linhTwo]);
  assert.deepEqual(groups.map((group) => [group.key, group.speaker]), [
    ["Speaker 1", "Linh"],
    ["Speaker 2", "Linh"],
  ]);

  const tones = buildSpeakerTones([linhOne, linhTwo]);
  assert.equal(tones.size, 2);
  assert.notEqual(tones.get("Speaker 1"), tones.get("Speaker 2"));
});
