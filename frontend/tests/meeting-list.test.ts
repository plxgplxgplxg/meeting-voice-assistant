import assert from "node:assert/strict";
import { test } from "node:test";
import { buildListPage, listParamsToQuery, parseListParams } from "../src/lib/meeting-list.ts";
import { foldText } from "../src/lib/text-fold.ts";
import type { Meeting } from "../src/types/api.ts";

const meeting = (index: number, title = `Họp ${index}`): Meeting =>
  ({
    id: `id-${index}`,
    title,
    status: index % 2 === 0 ? "ready" : "processing",
    duration_seconds: index * 10,
    created_at: `2026-12-${String(index).padStart(2, "0")}T00:00:00Z`,
  }) as unknown as Meeting;

const params = (query: string) => parseListParams(new URLSearchParams(query));

test("foldText ignores diacritics, case and đ", () => {
  assert.equal(foldText("Kế Hoạch Đầu Tư"), "ke hoach dau tu");
});

test("search is accent-insensitive", () => {
  const page = buildListPage([meeting(1, "Kế hoạch quý 4"), meeting(2, "Họp sprint")], params("q=KE HOACH"));
  assert.deepEqual(page.items.map((m) => m.id), ["id-1"]);
});

test("57 meetings split into pages of 10", () => {
  const all = Array.from({ length: 57 }, (_, i) => meeting(i + 1));
  const sizes = [1, 2, 3, 4, 5, 6].map((page) => buildListPage(all, params(`page=${page}`)).items.length);
  assert.deepEqual(sizes, [10, 10, 10, 10, 10, 7]);
});

test("invalid and out-of-range pages fall back and are flagged", () => {
  const all = Array.from({ length: 11 }, (_, i) => meeting(i + 1));
  for (const raw of ["0", "-1", "abc"]) {
    const page = buildListPage(all, params(`page=${raw}`));
    assert.equal(page.page, 1);
    assert.equal(page.invalidPage, true);
  }
  const past = buildListPage(all, params("page=999"));
  assert.equal(past.page, 2);
  assert.equal(past.invalidPage, true);
});

test("sorting by title and duration", () => {
  const all = [meeting(1, "B"), meeting(2, "A"), meeting(3, "C")];
  assert.deepEqual(buildListPage(all, params("sort=title")).items.map((m) => m.title), ["A", "B", "C"]);
  assert.deepEqual(buildListPage(all, params("sort=duration")).items.map((m) => m.id), ["id-3", "id-2", "id-1"]);
});

test("query string omits defaults and round-trips", () => {
  const parsed = params("q=hop&status=ready&sort=oldest&page=2");
  assert.equal(listParamsToQuery(parsed), "q=hop&status=ready&sort=oldest&page=2");
  assert.equal(listParamsToQuery(params("")), "");
});

test("findMatches returns offsets in the original text", async () => {
  const { findMatches } = await import("../src/lib/text-fold.ts");
  assert.deepEqual(findMatches("Kế hoạch kế tiếp", "ke"), [
    { start: 0, end: 2 },
    { start: 9, end: 11 },
  ]);
  assert.deepEqual(findMatches("abc", "  "), []);
});

test("displaySpeaker maps raw diarisation labels and keeps custom names", async () => {
  const { displaySpeaker } = await import("../src/lib/speaker-label.ts");
  assert.equal(displaySpeaker("SPEAKER_00"), "Người nói 1");
  assert.equal(displaySpeaker("speaker_12"), "Người nói 13");
  assert.equal(displaySpeaker("Thùy Minh"), "Thùy Minh");
});

test("formatIsoDate renders d/m/yyyy", async () => {
  const { formatIsoDate } = await import("../src/lib/utils.ts");
  assert.equal(formatIsoDate("2026-12-09"), "9/12/2026");
  assert.equal(formatIsoDate("2026-12-12T00:00:00Z"), "12/12/2026");
  assert.equal(formatIsoDate("không rõ"), "không rõ");
});

test("parseAnswerBlocks turns pipe tables into table blocks and keeps prose", async () => {
  const { parseAnswerBlocks } = await import("../src/lib/answer-blocks.ts");
  const blocks = parseAnswerBlocks("Có 2 việc:\n\n| Việc | Hạn |\n|---|---|\n| A | 1/1 |\n| B |\n\nHết.");
  assert.equal(blocks.length, 3);
  assert.deepEqual(blocks[1], { kind: "table", header: ["Việc", "Hạn"], rows: [["A", "1/1"], ["B", ""]] });
  assert.equal(blocks[2].kind === "text" && blocks[2].text.trim(), "Hết.");
  assert.deepEqual(parseAnswerBlocks("a | b\nkhông phải bảng"), [{ kind: "text", text: "a | b\nkhông phải bảng" }]);
});
