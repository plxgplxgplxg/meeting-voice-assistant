import assert from "node:assert/strict";
import { test } from "node:test";
import { formatCountdown, readPendingOrder, secondsLeft } from "../src/lib/checkout.ts";

const NOW = Date.parse("2026-12-23T10:00:00Z");
const order = (expires_at: string): string => JSON.stringify({ order_code: "MVA0000000001", expires_at });

test("a saved order is reused until shortly before it expires", () => {
  assert.equal(readPendingOrder(order("2026-12-23T10:20:00Z"), NOW)?.order_code, "MVA0000000001");
  assert.equal(readPendingOrder(order("2026-12-23T10:00:30Z"), NOW), null);
  assert.equal(readPendingOrder(order("2026-12-23T09:00:00Z"), NOW), null);
});

test("missing or malformed storage creates a new order", () => {
  assert.equal(readPendingOrder(null, NOW), null);
  assert.equal(readPendingOrder("{", NOW), null);
  assert.equal(readPendingOrder("{}", NOW), null);
});

test("the countdown never goes below zero", () => {
  assert.equal(formatCountdown(secondsLeft("2026-12-23T10:29:05Z", NOW)), "29:05");
  assert.equal(secondsLeft("2026-12-23T09:59:00Z", NOW), 0);
});
