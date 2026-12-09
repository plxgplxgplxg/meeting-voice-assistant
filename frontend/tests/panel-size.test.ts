import assert from "node:assert/strict";
import { test } from "node:test";
import {
  clampSize,
  computeFillHeight,
  computeMaxSize,
  nextSizeFromKey,
  readStoredSize,
  writeStoredSize,
  type SizeStorage,
} from "../src/lib/panel-size.ts";

const LIMITS = { min: 100, max: 400 };

function memoryStorage(initial: Record<string, string> = {}): SizeStorage & { data: Record<string, string> } {
  const data = { ...initial };
  return {
    data,
    getItem: (key) => (key in data ? data[key] : null),
    setItem: (key, value) => {
      data[key] = value;
    },
  };
}

test("clampSize keeps a value inside the limits and rounds it", () => {
  assert.equal(clampSize(250.6, LIMITS), 251);
  assert.equal(clampSize(20, LIMITS), 100);
  assert.equal(clampSize(900, LIMITS), 400);
});

test("clampSize falls back to the minimum for non-finite input", () => {
  assert.equal(clampSize(Number.NaN, LIMITS), 100);
  assert.equal(clampSize(Number.POSITIVE_INFINITY, LIMITS), 100);
});

test("clampSize lets the minimum win when the limits cross", () => {
  assert.equal(clampSize(300, { min: 360, max: 200 }), 360);
});

test("computeMaxSize leaves room for the sibling", () => {
  assert.equal(computeMaxSize(1000, 400, 760), 600);
  assert.equal(computeMaxSize(1600, 400, 760), 760);
});

test("computeMaxSize uses the hard cap while the container is unmeasured", () => {
  assert.equal(computeMaxSize(0, 400, 760), 760);
  assert.equal(computeMaxSize(Number.NaN, 400, 760), 760);
});

test("computeFillHeight ends the workspace at the viewport bottom", () => {
  assert.equal(computeFillHeight(1000, 220, 16, 512), 764);
});

test("computeFillHeight never goes below the minimum", () => {
  assert.equal(computeFillHeight(600, 300, 16, 512), 512);
});

test("readStoredSize returns a stored value clamped to the limits", () => {
  assert.equal(readStoredSize(memoryStorage({ k: "250" }), "k", LIMITS), 250);
  assert.equal(readStoredSize(memoryStorage({ k: "9999" }), "k", LIMITS), 400);
});

test("readStoredSize ignores missing, empty and malformed values", () => {
  assert.equal(readStoredSize(memoryStorage(), "k", LIMITS), null);
  assert.equal(readStoredSize(memoryStorage({ k: "" }), "k", LIMITS), null);
  assert.equal(readStoredSize(memoryStorage({ k: "abc" }), "k", LIMITS), null);
  assert.equal(readStoredSize(memoryStorage({ k: "-5" }), "k", LIMITS), null);
  assert.equal(readStoredSize(null, "k", LIMITS), null);
});

test("readStoredSize survives a storage that throws", () => {
  const blocked: SizeStorage = {
    getItem: () => {
      throw new Error("blocked");
    },
    setItem: () => undefined,
  };
  assert.equal(readStoredSize(blocked, "k", LIMITS), null);
});

test("writeStoredSize stores the size as text and tolerates a failing storage", () => {
  const storage = memoryStorage();
  writeStoredSize(storage, "k", 320);
  assert.equal(storage.data.k, "320");

  const full: SizeStorage = {
    getItem: () => null,
    setItem: () => {
      throw new Error("quota");
    },
  };
  assert.doesNotThrow(() => writeStoredSize(full, "k", 320));
  assert.doesNotThrow(() => writeStoredSize(null, "k", 320));
});

const keyBase = { size: 200, limits: LIMITS, step: 20 } as const;

test("a right-hand panel grows with ArrowLeft and shrinks with ArrowRight", () => {
  const input = { ...keyBase, orientation: "vertical", invert: true } as const;
  assert.equal(nextSizeFromKey({ ...input, key: "ArrowLeft" }), 220);
  assert.equal(nextSizeFromKey({ ...input, key: "ArrowRight" }), 180);
});

test("a bottom panel grows with ArrowUp and shrinks with ArrowDown", () => {
  const input = { ...keyBase, orientation: "horizontal", invert: true } as const;
  assert.equal(nextSizeFromKey({ ...input, key: "ArrowUp" }), 220);
  assert.equal(nextSizeFromKey({ ...input, key: "ArrowDown" }), 180);
});

test("a non-inverted handle grows toward the end", () => {
  const input = { ...keyBase, orientation: "vertical", invert: false } as const;
  assert.equal(nextSizeFromKey({ ...input, key: "ArrowRight" }), 220);
});

test("arrows of the other axis do nothing", () => {
  const input = { ...keyBase, orientation: "vertical", invert: true } as const;
  assert.equal(nextSizeFromKey({ ...input, key: "ArrowUp" }), null);
  assert.equal(nextSizeFromKey({ ...input, key: "a" }), null);
});

test("Shift multiplies the step and the result stays inside the limits", () => {
  const input = { ...keyBase, orientation: "vertical", invert: true, shiftKey: true } as const;
  assert.equal(nextSizeFromKey({ ...input, key: "ArrowLeft" }), 280);
  assert.equal(nextSizeFromKey({ ...input, size: 390, key: "ArrowLeft" }), 400);
  assert.equal(nextSizeFromKey({ ...input, size: 110, key: "ArrowRight" }), 100);
});

test("Home and End jump to the limits", () => {
  const input = { ...keyBase, orientation: "horizontal", invert: true } as const;
  assert.equal(nextSizeFromKey({ ...input, key: "Home" }), 100);
  assert.equal(nextSizeFromKey({ ...input, key: "End" }), 400);
});
