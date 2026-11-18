import assert from "node:assert/strict";
import { test } from "node:test";
import {
  REVISION_CONFLICT_CODE,
  REVISION_CONFLICT_MESSAGE,
  explainConflict,
  isRevisionConflict,
  withRevision,
} from "../src/lib/transcript-revision.ts";

const conflict = { status: 409, code: REVISION_CONFLICT_CODE, message: "The transcript changed" };

test("only a 409 with the revision conflict code is a conflict", () => {
  assert.equal(isRevisionConflict(conflict), true);
  assert.equal(isRevisionConflict({ status: 409, code: "ALREADY_REVERTED" }), false);
  assert.equal(isRevisionConflict({ status: 422, code: REVISION_CONFLICT_CODE }), false);
  assert.equal(isRevisionConflict(new Error("boom")), false);
  assert.equal(isRevisionConflict(null), false);
});

test("a conflict is explained in Vietnamese and keeps its status and code", () => {
  const explained = explainConflict(conflict) as typeof conflict;
  assert.equal(explained.message, REVISION_CONFLICT_MESSAGE);
  assert.equal(explained.status, 409);
  assert.equal(explained.code, REVISION_CONFLICT_CODE);
});

test("other errors pass through untouched", () => {
  const other = { status: 500, message: "oops" };
  assert.equal(explainConflict(other), other);
});

test("the cached revision only moves forward", () => {
  const meeting = { id: "m", transcript_revision: 3 };

  assert.deepEqual(withRevision(meeting, 4), { id: "m", transcript_revision: 4 });
  assert.equal(withRevision(meeting, 3), meeting);
  assert.equal(withRevision(meeting, 2), meeting);
  assert.equal(withRevision(undefined, 5), undefined);
});
