import assert from "node:assert/strict";
import { test } from "node:test";
import { backoffDelay, mergeSegments, parseEventFrames } from "../src/lib/meeting-events.ts";

const frame = (event: string, data: object, id?: string): string =>
  `${id ? `id: ${id}\n` : ""}event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;

test("frames keep their id and the unfinished tail is returned", () => {
  const text = frame("status", { status: "recording" }) + frame("segment", { kind: "draft" }, "draft:0:2") + "event: seg";
  const { frames, rest } = parseEventFrames(text);
  assert.deepEqual(frames.map((f) => [f.event, f.id]), [["status", null], ["segment", "draft:0:2"]]);
  assert.equal(rest, "event: seg");
});

test("keep-alive comments and malformed frames are skipped", () => {
  const { frames } = parseEventFrames(`: keep-alive\n\nevent: x\ndata: {oops\n\n${frame("gone", {})}`);
  assert.deepEqual(frames.map((f) => f.event), ["gone"]);
});

test("reconnect delay doubles up to thirty seconds", () => {
  assert.deepEqual([1, 2, 3, 4, 5, 6, 7].map(backoffDelay), [1000, 2000, 4000, 8000, 16000, 30000, 30000]);
});

test("merging segments ignores repeats and keeps order", () => {
  const item = (order: number) => ({ id: `s${order}`, sequence_order: order, start_time: order, end_time: order + 1, content: `c${order}` });
  const first = mergeSegments([], [item(2), item(1)]);
  assert.deepEqual(first.map((s) => s.order), [1, 2]);
  const second = mergeSegments(first, [item(2), item(3)]);
  assert.deepEqual(second.map((s) => s.order), [1, 2, 3]);
  assert.equal(mergeSegments(second, [item(3)]), second);
});
