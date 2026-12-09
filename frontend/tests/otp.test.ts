import assert from "node:assert/strict";
import test from "node:test";
import { isCompleteOtp, otpButtonLabel, sanitizeOtp } from "../src/lib/otp.ts";

test("sanitizeOtp keeps at most six digits", () => {
  assert.equal(sanitizeOtp("12a3 45-678"), "123456");
  assert.equal(sanitizeOtp(""), "");
});

test("isCompleteOtp needs exactly six digits", () => {
  assert.equal(isCompleteOtp("123456"), true);
  assert.equal(isCompleteOtp("12345"), false);
  assert.equal(isCompleteOtp("12345a"), false);
});

test("the send button counts down, then offers a resend", () => {
  assert.equal(otpButtonLabel(0, false), "Gửi mã");
  assert.equal(otpButtonLabel(45, true), "Gửi lại sau 45s");
  assert.equal(otpButtonLabel(0, true), "Gửi lại mã");
});
