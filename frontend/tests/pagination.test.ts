import assert from "node:assert/strict";
import { test } from "node:test";
import { getPageItems } from "../src/lib/pagination.ts";

test("few pages are all listed", () => {
  assert.deepEqual(getPageItems(1, 3), [1, 2, 3]);
  assert.deepEqual(getPageItems(1, 1), [1]);
});

test("far pages collapse into gaps around the current page", () => {
  assert.deepEqual(getPageItems(1, 10), [1, 2, "gap", 10]);
  assert.deepEqual(getPageItems(5, 10), [1, "gap", 4, 5, 6, "gap", 10]);
  assert.deepEqual(getPageItems(10, 10), [1, "gap", 9, 10]);
  assert.deepEqual(getPageItems(3, 5), [1, 2, 3, 4, 5]);
});
