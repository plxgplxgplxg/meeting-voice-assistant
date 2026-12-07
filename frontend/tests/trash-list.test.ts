import assert from "node:assert/strict";
import { test } from "node:test";
import { buildTrashPage, daysRemaining, TRASH_PAGE_SIZE, type TrashEntry } from "../src/lib/trash-list.ts";

const NOW = new Date("2026-12-10T12:00:00Z");

const entry = (id: string, title: string, deletedDaysAgo: number): TrashEntry => {
  const deleted = new Date(NOW.getTime() - deletedDaysAgo * 86_400_000);
  const purge = new Date(deleted.getTime() + 30 * 86_400_000);
  return { id, title, deleted_at: deleted.toISOString(), purge_at: purge.toISOString() };
};

const base = { query: "", time: "all", sort: "deleted_desc", page: 1 } as const;

test("daysRemaining rounds up and never goes negative", () => {
  assert.equal(daysRemaining("2026-12-10T13:00:00Z", NOW), 1);
  assert.equal(daysRemaining("2026-12-20T12:00:00Z", NOW), 10);
  assert.equal(daysRemaining("2026-12-01T12:00:00Z", NOW), 0);
});

test("search ignores diacritics and case", () => {
  const entries = [entry("a", "Kế hoạch quý 4", 1), entry("b", "Họp nhóm", 2)];
  const page = buildTrashPage(entries, { ...base, query: "ke hoach" }, NOW);
  assert.deepEqual(page.items.map((item) => item.id), ["a"]);
});

test("time filters keep today, last week and soon-to-expire items", () => {
  const entries = [entry("fresh", "Mới", 0.1), entry("week", "Tuần", 5), entry("old", "Cũ", 25)];
  const ids = (time: "today" | "week" | "expiring") =>
    buildTrashPage(entries, { ...base, time }, NOW).items.map((item) => item.id);
  assert.deepEqual(ids("today"), ["fresh"]);
  assert.deepEqual(ids("week"), ["fresh", "week"]);
  assert.deepEqual(ids("expiring"), ["old"]);
});

test("sort orders by deletion time, expiry and title", () => {
  const entries = [entry("b", "Bravo", 3), entry("a", "Alpha", 1), entry("c", "Charlie", 2)];
  const order = (sort: "deleted_desc" | "deleted_asc" | "expiring" | "title") =>
    buildTrashPage(entries, { ...base, sort }, NOW).items.map((item) => item.id);
  assert.deepEqual(order("deleted_desc"), ["a", "c", "b"]);
  assert.deepEqual(order("deleted_asc"), ["b", "c", "a"]);
  assert.deepEqual(order("expiring"), ["b", "c", "a"]);
  assert.deepEqual(order("title"), ["a", "b", "c"]);
});

test("paging clamps the page and reports every matching id for select all", () => {
  const entries = Array.from({ length: TRASH_PAGE_SIZE + 3 }, (_, i) => entry(`id-${i}`, `Họp ${i}`, i));
  const second = buildTrashPage(entries, { ...base, page: 2 }, NOW);
  assert.equal(second.items.length, 3);
  assert.equal(second.pageCount, 2);
  assert.equal(second.matchingIds.length, entries.length);

  const clamped = buildTrashPage(entries, { ...base, page: 99 }, NOW);
  assert.equal(clamped.page, 2);
  assert.equal(buildTrashPage([], base, NOW).pageCount, 1);
});
