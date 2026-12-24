import assert from "node:assert/strict";
import { test } from "node:test";
import { groupLinesByTurn } from "../src/lib/room-turns.ts";

const line = (order: number, start: number) => ({ id: `l${order}`, order, start, end: start + 1, text: `${order}`, speaker: null });
const turn = (id: string, start: number) => ({ id, recorder_user_id: null, label: id, audio_offset_start: start, audio_offset_end: null });

test("lines are grouped under the turn that was open when they started", () => {
  const groups = groupLinesByTurn([line(0, 0), line(1, 5), line(2, 10), line(3, 12)], [turn("b", 10), turn("a", 0)]);
  assert.deepEqual(groups.map((group) => [group.turn?.id, group.lines.map((item) => item.order)]), [["a", [0, 1]], ["b", [2, 3]]]);
});

test("lines before any turn stay in a group without a heading", () => {
  const groups = groupLinesByTurn([line(0, 1), line(1, 6)], [turn("a", 5)]);
  assert.deepEqual(groups.map((group) => group.turn?.id ?? null), [null, "a"]);
  assert.deepEqual(groupLinesByTurn([], [turn("a", 0)]), []);
});
