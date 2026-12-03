import assert from "node:assert/strict";
import { test } from "node:test";
import { operationIndexesForSegments, pageCount } from "../src/lib/proposal-pages.ts";

test("page indexes pick the operations of the segments on the page", () => {
  const operations = [
    { op: "update_text", segment_id: "a" },
    { op: "update_text", segment_id: "b" },
    { op: "redact", segment_ids: ["c"] },
  ];
  assert.deepEqual(operationIndexesForSegments(operations, ["b", "c"]), [1, 2]);
  assert.deepEqual(operationIndexesForSegments(operations, []), []);
});

test("an operation spanning several segments disables page-by-page approval", () => {
  const operations = [
    { op: "update_text", segment_id: "a" },
    { op: "reassign_speaker", segment_ids: ["a", "b"] },
  ];
  assert.equal(operationIndexesForSegments(operations, ["a"]), null);
});

test("an operation without a target disables page-by-page approval", () => {
  assert.equal(operationIndexesForSegments([{ op: "merge_segments" }], ["a"]), null);
});

test("page count rounds up and is at least one", () => {
  assert.equal(pageCount(0, 50), 1);
  assert.equal(pageCount(50, 50), 1);
  assert.equal(pageCount(51, 50), 2);
  assert.equal(pageCount(5000, 50), 100);
});
