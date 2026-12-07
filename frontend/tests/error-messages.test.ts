import assert from "node:assert/strict";
import { test } from "node:test";
import { localizeApiError } from "../src/lib/error-messages.ts";

test("a known code is shown in Vietnamese instead of the backend text", () => {
  assert.equal(
    localizeApiError("INVALID_CREDENTIALS", "Incorrect email or password."),
    "Email hoặc mật khẩu không đúng."
  );
  assert.match(localizeApiError("PLAN_FEATURE_REQUIRED", "Export format 'docx' ..."), /nâng cấp gói/);
  assert.match(localizeApiError("QUOTA_EXCEEDED", "Monthly recording quota exhausted"), /thời lượng ghi âm/);
  assert.match(localizeApiError("TRANSCRIPT_REVERT_CONFLICT", "A later edit conflicts"), /chỉnh sửa sau đó/);
});

test("an unknown or missing code keeps the backend message", () => {
  assert.equal(localizeApiError("VALIDATION_FAILED", "email: value is not valid"), "email: value is not valid");
  assert.equal(localizeApiError(undefined, "Lỗi yêu cầu: Bad Gateway"), "Lỗi yêu cầu: Bad Gateway");
});

test("getErrorMessage hides unmapped server error text but keeps client error text", async () => {
  const { getErrorMessage } = await import("../src/lib/api/client.ts");
  assert.match(getErrorMessage({ message: "Traceback boom", status: 500 }, ""), /Máy chủ/);
  assert.equal(getErrorMessage({ message: "Tiêu đề quá dài", status: 422 }, ""), "Tiêu đề quá dài");
  assert.match(getErrorMessage({ message: "x", status: 503, code: "AI_UNAVAILABLE" }, ""), /AI/);
});
