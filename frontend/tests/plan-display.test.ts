import assert from "node:assert/strict";
import { test } from "node:test";
import {
  allowedExportFormats,
  describePlanFeatures,
  isUnlimitedMinutes,
} from "../src/lib/plan-display.ts";
import type { Plan } from "../src/types/api.ts";

const plan = (overrides: Partial<Plan>): Plan => ({
  id: "1",
  slug: "free",
  name: "Gói Miễn Phí",
  description: null,
  price_amount: 0,
  currency: "VND",
  billing_interval: "monthly",
  total_duration_limit_minutes: 30,
  features: {},
  is_default: true,
  is_active: true,
  ...overrides,
});

test("zero and legacy huge limits mean unlimited, finite limits do not", () => {
  assert.equal(isUnlimitedMinutes(0), true);
  assert.equal(isUnlimitedMinutes(999999), true);
  assert.equal(isUnlimitedMinutes(10000), true);
  assert.equal(isUnlimitedMinutes(600), false);
  assert.equal(isUnlimitedMinutes(30), false);
});

test("a free plan advertises only the formats the backend allows", () => {
  const lines = describePlanFeatures(
    plan({
      features: {
        max_meetings: 5,
        export_formats: ["txt", "json"],
        rag_questions: 20,
        agent_tools: false,
      },
    })
  ).map((line) => line.label);

  assert.deepEqual(lines, [
    "30 phút ghi âm / tháng",
    "Tối đa 5 cuộc họp",
    "Xuất TXT, JSON",
    "20 câu hỏi cho trợ lý / tháng",
  ]);
});

test("an unlimited paid plan lists its tools and highlights paid-only capabilities", () => {
  const lines = describePlanFeatures(
    plan({
      slug: "business",
      total_duration_limit_minutes: 0,
      features: {
        max_meetings: "unlimited",
        export_formats: ["docx", "srt"],
        rag_questions: "unlimited",
        agent_tools: true,
        speaker_diarization: true,
      },
    })
  );

  assert.deepEqual(
    lines.map((line) => line.label),
    [
      "Không giới hạn thời lượng họp",
      "Không giới hạn số cuộc họp",
      "Xuất Word (.docx), SRT",
      "Hỏi đáp với trợ lý không giới hạn",
      "Trợ lý sửa transcript và tạo tài liệu",
      "Phân tách người nói (Diarization)",
    ]
  );
  assert.deepEqual(
    lines.filter((line) => line.highlighted).map((line) => line.label),
    ["Trợ lý sửa transcript và tạo tài liệu", "Phân tách người nói (Diarization)"]
  );
});

test("missing features add no lines beyond the duration", () => {
  assert.deepEqual(
    describePlanFeatures(plan({ features: {} })).map((line) => line.label),
    ["30 phút ghi âm / tháng"]
  );
});

test("allowed export formats follow the plan, and stay unknown until the plan is known", () => {
  const plans = [
    plan({ slug: "free", features: { export_formats: ["txt", "json"] } }),
    plan({ slug: "pro", features: { export_formats: ["docx", "txt", "srt", "vtt", "json"] } }),
  ];

  assert.deepEqual(Array.from(allowedExportFormats(plans, "free") ?? []), ["txt", "json"]);
  assert.equal(allowedExportFormats(plans, "pro")?.has("docx"), true);
  assert.equal(allowedExportFormats(undefined, "free"), null);
  assert.equal(allowedExportFormats(plans, undefined), null);
  assert.equal(allowedExportFormats(plans, "missing"), null);
  assert.equal(allowedExportFormats([plan({ slug: "free", features: {} })], "free"), null);
});
