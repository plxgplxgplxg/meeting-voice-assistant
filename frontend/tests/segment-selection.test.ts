import assert from "node:assert/strict";
import { test } from "node:test";
import { pruneSelection, selectionState, selectSegments, toggleSegments } from "../src/lib/segment-selection.ts";

test("toggling adds a missing group and removes a fully selected one", () => {
  assert.deepEqual(toggleSegments(["a"], ["b", "c"]), ["a", "b", "c"]);
  assert.deepEqual(toggleSegments(["a", "b", "c"], ["b", "c"]), ["a"]);
  assert.deepEqual(toggleSegments(["a", "b"], ["b", "c"]), ["a", "b", "c"]);
});

test("the limit caps the selection", () => {
  assert.deepEqual(toggleSegments(["a", "b"], ["c", "d"], 3), ["a", "b", "c"]);
  assert.deepEqual(selectSegments([], ["a", "b", "c"], 2), ["a", "b"]);
});

test("select all keeps earlier picks and skips duplicates", () => {
  assert.deepEqual(selectSegments(["b"], ["a", "b", "c"]), ["b", "a", "c"]);
});

test("tri-state reflects how much is selected and respects the limit", () => {
  const ids = ["a", "b", "c"];
  assert.equal(selectionState(new Set(), ids), "none");
  assert.equal(selectionState(new Set(["a"]), ids), "some");
  assert.equal(selectionState(new Set(ids), ids), "all");
  assert.equal(selectionState(new Set(["a", "b"]), ids, 2), "all");
  assert.equal(selectionState(new Set(), []), "none");
});

test("pruning drops vanished ids and keeps the same array when nothing changed", () => {
  const selected = ["a", "b"];
  assert.equal(pruneSelection(selected, new Set(["a", "b", "c"])), selected);
  assert.deepEqual(pruneSelection(selected, new Set(["b"])), ["b"]);
});
