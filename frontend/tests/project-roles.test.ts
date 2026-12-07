import assert from "node:assert/strict";
import { test } from "node:test";
import { INVITE_ROLES, ROLE_LABELS, buildInviteUrl, describeActivity } from "../src/lib/project-roles.ts";

test("owners cannot be chosen as an invite role", () => {
  assert.deepEqual([...INVITE_ROLES], ["editor", "viewer"]);
  assert.ok(INVITE_ROLES.every((role) => ROLE_LABELS[role]));
});

test("the join link carries the encoded token on the join page", () => {
  assert.equal(buildInviteUrl("https://app.example.com", "a b/c"), "https://app.example.com/projects/join?link=a%20b%2Fc");
});

test("activity entries read as a phrase after the actor", () => {
  assert.equal(describeActivity("project_created", {}), "đã tạo dự án");
  assert.equal(describeActivity("member_added", { name: "Lan", role: "editor" }), "đã thêm Lan (Biên tập viên)");
  assert.equal(describeActivity("member_joined", {}), "Một thành viên đã tham gia dự án");
  assert.equal(describeActivity("invitation_sent", { email: "a@b.vn" }), "đã mời a@b.vn");
  assert.equal(describeActivity("invite_link_updated", { enabled: true }), "đã bật liên kết mời");
  assert.equal(describeActivity("invite_link_updated", { enabled: false }), "đã tắt liên kết mời");
});

test("unknown activity names fall back to a neutral phrase", () => {
  assert.equal(describeActivity("something_new", {}), "đã thực hiện một thay đổi");
});
