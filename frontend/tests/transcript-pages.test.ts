import assert from "node:assert/strict";
import { test } from "node:test";
import { clampPage, pageCountFor, pageOfIndex, pageSlice } from "../src/lib/transcript-pages.ts";

test("page count rounds up and an empty list has one page", () => {
  assert.equal(pageCountFor(0, 10), 1);
  assert.equal(pageCountFor(10, 10), 1);
  assert.equal(pageCountFor(11, 10), 2);
});

test("clamping tolerates garbage", () => {
  assert.equal(clampPage(0, 5), 1);
  assert.equal(clampPage(9, 5), 5);
  assert.equal(clampPage(Number.NaN, 5), 1);
  assert.equal(clampPage(2.7, 5), 2);
});

test("an item's page follows its position", () => {
  assert.equal(pageOfIndex(0, 10), 1);
  assert.equal(pageOfIndex(9, 10), 1);
  assert.equal(pageOfIndex(10, 10), 2);
  assert.equal(pageOfIndex(-4, 10), 1);
});

test("slicing returns the requested page and clamps out-of-range pages", () => {
  const items = Array.from({ length: 25 }, (_, index) => index);
  assert.deepEqual(pageSlice(items, 1, 10), items.slice(0, 10));
  assert.deepEqual(pageSlice(items, 3, 10), items.slice(20));
  assert.deepEqual(pageSlice(items, 99, 10), items.slice(20));
});
