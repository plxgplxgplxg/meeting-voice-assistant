import assert from "node:assert/strict";
import { test } from "node:test";
import { applyProgressUpdate, displayPercent, stageLabel, type ProgressUpdate } from "../src/lib/processing-progress.ts";
import type { Meeting } from "../src/types/api.ts";

function meeting(id: string, overrides: Partial<Meeting> = {}): Meeting {
  return { id, title: id, status: "transcribing", summary_status: "none", index_status: "none", progress: null, ...overrides } as Meeting;
}

const update: ProgressUpdate = {
  meeting_id: "b",
  status: "transcribing",
  summary_status: "none",
  index_status: "none",
  progress: { percent: 40, stage: "transcribing" },
};

test("an update changes only the matching meeting and keeps the others by reference", () => {
  const list = [meeting("a"), meeting("b")];
  const next = applyProgressUpdate(list, update);
  assert.notEqual(next, list);
  assert.equal(next[0], list[0]);
  assert.deepEqual(next[1].progress, { percent: 40, stage: "transcribing" });
});

test("an identical update or an unknown meeting returns the same list", () => {
  const list = [meeting("a"), meeting("b", { progress: update.progress })];
  assert.equal(applyProgressUpdate(list, update), list);
  assert.equal(applyProgressUpdate(list, { ...update, meeting_id: "zzz" }), list);
});

test("a stage change updates the status fields too", () => {
  const list = [meeting("b")];
  const next = applyProgressUpdate(list, {
    ...update,
    status: "summarizing",
    summary_status: "pending",
    progress: { percent: 75, stage: "finalizing" },
  });
  assert.equal(next[0].status, "summarizing");
  assert.equal(next[0].summary_status, "pending");
});

test("labels and percent are display safe", () => {
  assert.equal(stageLabel({ percent: 5, stage: "transcribing" }), "Đang phiên âm");
  assert.equal(displayPercent({ percent: 41.6, stage: "queued" }), 42);
  assert.equal(displayPercent({ percent: 140, stage: "queued" }), 100);
  assert.equal(displayPercent({ percent: -3, stage: "queued" }), 0);
});
