import assert from "node:assert/strict";
import test from "node:test";
import { showsFloatingAssistant } from "../src/lib/floating-assistant.ts";

test("the floating assistant steps aside on the page of one recording", () => {
  assert.equal(showsFloatingAssistant("/meetings/3f2a9c1e-0000-4000-8000-000000000001"), false);
  assert.equal(showsFloatingAssistant("/meetings/abc/edit"), false);
});

test("the floating assistant shows on the list pages", () => {
  for (const path of ["/meetings", "/projects", "/projects/abc", "/live", "/trash", "/settings/profile"]) {
    assert.equal(showsFloatingAssistant(path), true, path);
  }
});
