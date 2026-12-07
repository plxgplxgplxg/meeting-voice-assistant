import assert from "node:assert/strict";
import { test } from "node:test";
import {
  allowsGuestAccess,
  buildLoginUrl,
  safeNextPath,
} from "../src/lib/auth-redirect.ts";

test("only same-site paths are accepted as the post-login destination", () => {
  assert.equal(safeNextPath("/meetings/abc?share=t"), "/meetings/abc?share=t");
  assert.equal(safeNextPath("/"), "/meetings");
  assert.equal(safeNextPath(null), "/meetings");
  assert.equal(safeNextPath(""), "/meetings");
  assert.equal(safeNextPath("https://evil.example/phish"), "/meetings");
  assert.equal(safeNextPath("//evil.example"), "/meetings");
  assert.equal(safeNextPath("/\\evil.example"), "/meetings");
  assert.equal(safeNextPath("meetings/abc"), "/meetings");
});

test("the login url carries the denied page, encoded", () => {
  assert.equal(
    buildLoginUrl("/meetings/abc?tab=chat&x=1"),
    "/login?next=%2Fmeetings%2Fabc%3Ftab%3Dchat%26x%3D1"
  );
  assert.equal(safeNextPath(decodeURIComponent(buildLoginUrl("/live").split("next=")[1])), "/live");
});

test("a meeting opened through a share link needs no sign-in", () => {
  assert.equal(allowsGuestAccess("/meetings/abc", "?share=token123"), true);
  assert.equal(allowsGuestAccess("/meetings/abc/", "share=token123"), true);
  assert.equal(allowsGuestAccess("/meetings/abc", ""), false);
  assert.equal(allowsGuestAccess("/meetings/abc", "?share="), false);
});

test("share tokens do not unlock any other page", () => {
  assert.equal(allowsGuestAccess("/", "?share=token123"), false);
  assert.equal(allowsGuestAccess("/live", "?share=token123"), false);
  assert.equal(allowsGuestAccess("/settings/profile", "?share=token123"), false);
  assert.equal(allowsGuestAccess("/meetings/abc/extra", "?share=token123"), false);
});
