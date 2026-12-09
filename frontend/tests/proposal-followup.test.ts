import assert from "node:assert/strict";
import { test } from "node:test";
import { buildContinueMessage, describeRange, uncheckedRanges } from "../src/lib/proposal-followup.ts";

const range = { from_time: 750.4, to_time: 1500.2, segments: 40, normalize: true };

test("a range reads as clock times", () => {
  assert.equal(describeRange(range), "12:30 - 25:00");
});

test("the continue message carries exact seconds for the assistant's tool", () => {
  assert.equal(
    buildContinueMessage(range),
    "Chuẩn hóa dấu câu, chính tả tiếp đoạn từ 12:30 đến 25:00 (từ giây 750 đến giây 1501)."
  );
  assert.match(buildContinueMessage({ ...range, normalize: false }), /^Soát chính tả tiếp đoạn/);
});

test("proposals without stored ranges have nothing to continue", () => {
  assert.deepEqual(uncheckedRanges({ preview: {} }), []);
  assert.deepEqual(uncheckedRanges({ preview: { unchecked_ranges: [range] } as never }), [range]);
});
