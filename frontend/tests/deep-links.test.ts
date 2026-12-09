import assert from "node:assert/strict";
import test from "node:test";
import { cardHref, cardLabelsIn, citationHref, meetingHref, parseMeetingTarget } from "../src/lib/deep-links.ts";

const MEETING = "11111111-1111-1111-1111-111111111111";

test("meetingHref only adds the parts that are present", () => {
  assert.equal(meetingHref(MEETING), `/meetings/${MEETING}`);
  assert.equal(meetingHref(MEETING, { time: 75.9 }), `/meetings/${MEETING}?t=75`);
  assert.equal(
    meetingHref(MEETING, { segmentId: "s1", time: 3, taskId: "t1" }),
    `/meetings/${MEETING}?segment=s1&t=3&task=t1`
  );
  assert.equal(meetingHref(MEETING, { time: -5 }), `/meetings/${MEETING}?t=0`);
});

test("cards link to their meeting and tasks also name the task", () => {
  const meeting = { type: "meeting", label: "M1", meeting_id: MEETING, title: "Họp", meeting_date: "2026-12-14" } as const;
  const task = {
    type: "task", label: "T1", task_id: "a1", meeting_id: MEETING, meeting_title: "Họp", meeting_date: "2026-12-14",
    description: "Soạn", assignee: "Thảo", status: "pending",
  } as const;
  assert.equal(cardHref(meeting), `/meetings/${MEETING}`);
  assert.equal(cardHref(task), `/meetings/${MEETING}?task=a1`);
});

test("only citations from another meeting get a link", () => {
  assert.equal(citationHref({ start_time: 5 }), null);
  assert.equal(
    citationHref({ meeting_id: MEETING, segment_id: "s9", start_time: 12.4 }),
    `/meetings/${MEETING}?segment=s9&t=12`
  );
});

test("parseMeetingTarget reads the query and ignores junk", () => {
  const target = parseMeetingTarget(new URLSearchParams("segment=s1&t=42&task=t9"));
  assert.deepEqual(target, { segmentId: "s1", time: 42, taskId: "t9" });
  assert.deepEqual(parseMeetingTarget(new URLSearchParams("t=abc")), { segmentId: null, time: null, taskId: null });
  assert.equal(parseMeetingTarget(new URLSearchParams("t=-3")).time, null);
});

test("cardLabelsIn lists each card label once, in order", () => {
  assert.deepEqual(cardLabelsIn("Có [M2] và [T1], lại [M2] cùng [S3]."), ["M2", "T1"]);
  assert.deepEqual(cardLabelsIn("Không có thẻ."), []);
});


test("deleted meeting cards lead to the trash, not a deleted meeting page", () => {
  assert.equal(cardHref({ type: "meeting", label: "M1", meeting_id: MEETING, title: "Họp", meeting_date: "2026-12-14", is_deleted: true }), "/trash");
});
