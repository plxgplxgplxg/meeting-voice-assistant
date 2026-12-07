import assert from "node:assert/strict";
import { test } from "node:test";
import {
  activeSentenceIndex,
  findPlayingSegment,
  segmentProgress,
  splitSentences,
} from "../src/lib/transcript-playback.ts";

const segments = [
  { id: "a", start_time: 0, end_time: 4 },
  { id: "b", start_time: 4, end_time: 9 },
  { id: "c", start_time: 12, end_time: 20 },
];

test("finds the fragment being spoken and keeps the previous one during a pause", () => {
  assert.equal(findPlayingSegment(segments, 0.1)?.id, "a");
  assert.equal(findPlayingSegment(segments, 4)?.id, "b");
  assert.equal(findPlayingSegment(segments, 10)?.id, "b");
  assert.equal(findPlayingSegment(segments, 12)?.id, "c");
  assert.equal(findPlayingSegment(segments, 999)?.id, "c");
});

test("nothing is current before playback starts or before the first fragment", () => {
  assert.equal(findPlayingSegment(segments, 0), null);
  assert.equal(findPlayingSegment(segments, -3), null);
  assert.equal(findPlayingSegment(segments, Number.NaN), null);
  assert.equal(findPlayingSegment([], 5), null);
  assert.equal(findPlayingSegment([{ start_time: 5, end_time: 6 }], 2), null);
});

test("splits sentences without losing characters and keeps decimals together", () => {
  const text = "Xin chào mọi người. Giá là 3.5 triệu? Được rồi...\nCảm ơn";
  const parts = splitSentences(text);
  assert.equal(parts.join(""), text);
  assert.deepEqual(parts.map((part) => part.trim()), [
    "Xin chào mọi người.",
    "Giá là 3.5 triệu?",
    "Được rồi...",
    "Cảm ơn",
  ]);
  assert.deepEqual(splitSentences(""), [""]);
  assert.deepEqual(splitSentences("Một câu không dấu"), ["Một câu không dấu"]);
});

test("maps playback progress onto the sentence being spoken", () => {
  const sentences = ["aaaa. ", "bbbb. ", "cccc."];
  assert.equal(activeSentenceIndex(sentences, 0), 0);
  assert.equal(activeSentenceIndex(sentences, 0.5), 1);
  assert.equal(activeSentenceIndex(sentences, 0.99), 2);
  assert.equal(activeSentenceIndex(sentences, 1), 2);
  assert.equal(activeSentenceIndex(sentences, -1), 0);
  assert.equal(activeSentenceIndex(["only"], 0.7), 0);
});

test("reports progress inside a fragment and clamps it", () => {
  const fragment = { start_time: 10, end_time: 20 };
  assert.equal(segmentProgress(fragment, 15), 0.5);
  assert.equal(segmentProgress(fragment, 5), 0);
  assert.equal(segmentProgress(fragment, 99), 1);
  assert.equal(segmentProgress({ start_time: 3, end_time: 3 }, 3), 0);
});
