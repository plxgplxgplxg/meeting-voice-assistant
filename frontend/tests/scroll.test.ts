import assert from "node:assert/strict";
import { test } from "node:test";
import { isNearBottom } from "../src/lib/scroll.ts";

test("a list scrolled to its end is near the bottom", () => {
  assert.equal(isNearBottom({ scrollHeight: 1000, scrollTop: 600, clientHeight: 400 }), true);
});

test("a list scrolled well above its end is not near the bottom", () => {
  assert.equal(isNearBottom({ scrollHeight: 1000, scrollTop: 100, clientHeight: 400 }), false);
});

test("the threshold decides how close counts", () => {
  const metrics = { scrollHeight: 1000, scrollTop: 560, clientHeight: 400 };
  assert.equal(isNearBottom(metrics, 40), false);
  assert.equal(isNearBottom(metrics, 41), true);
});
