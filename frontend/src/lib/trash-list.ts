import { foldText } from "./text-fold.ts";

export type TrashTimeFilter = "all" | "today" | "week" | "expiring";
export type TrashSortKey = "deleted_desc" | "deleted_asc" | "expiring" | "title";

/** Days a trashed item is kept before it is deleted for good (mirrors the backend). */
export const TRASH_RETENTION_DAYS = 30;

/** Items per page of the trash lists. */
export const TRASH_PAGE_SIZE = 10;

/** Days left before an item is deleted for good that count as "expiring soon". */
export const EXPIRING_SOON_DAYS = 7;

const DAY_MS = 86_400_000;

/** A trashed meeting or project in the shape the trash list works with. */
export interface TrashEntry {
  id: string;
  title: string;
  deleted_at: string;
  purge_at: string;
}

export interface TrashQuery {
  query: string;
  time: TrashTimeFilter;
  sort: TrashSortKey;
  page: number;
}

export interface TrashPage<T extends TrashEntry> {
  items: T[];
  total: number;
  page: number;
  pageCount: number;
  /** Every match of the filters across all pages, used by "select all". */
  matchingIds: string[];
}

/**
 * Whole days left before an item is removed for good, never below zero.
 *
 * @param purgeAt - ISO timestamp when the item is deleted for good.
 * @param now - Current time.
 * @returns Remaining days, rounded up so "today" counts as one day.
 */
export function daysRemaining(purgeAt: string, now: Date): number {
  return Math.max(0, Math.ceil((new Date(purgeAt).getTime() - now.getTime()) / DAY_MS));
}

function matchesTime(entry: TrashEntry, time: TrashTimeFilter, now: Date): boolean {
  const deletedAt = new Date(entry.deleted_at).getTime();
  switch (time) {
    case "today": {
      const startOfDay = new Date(now);
      startOfDay.setHours(0, 0, 0, 0);
      return deletedAt >= startOfDay.getTime();
    }
    case "week":
      return deletedAt >= now.getTime() - 7 * DAY_MS;
    case "expiring":
      return daysRemaining(entry.purge_at, now) <= EXPIRING_SOON_DAYS;
    default:
      return true;
  }
}

function compare(a: TrashEntry, b: TrashEntry, sort: TrashSortKey): number {
  switch (sort) {
    case "deleted_asc":
      return a.deleted_at.localeCompare(b.deleted_at);
    case "expiring":
      return a.purge_at.localeCompare(b.purge_at);
    case "title":
      return a.title.localeCompare(b.title, "vi");
    default:
      return b.deleted_at.localeCompare(a.deleted_at);
  }
}

/**
 * Filter, sort and page the trash entries.
 *
 * @param entries - All trashed items.
 * @param params - Search text, deletion-time filter, sort order and the requested page.
 * @param now - Current time, injectable for tests.
 * @returns One page of items plus totals; the page is clamped to the valid range.
 */
export function buildTrashPage<T extends TrashEntry>(
  entries: readonly T[],
  params: TrashQuery,
  now: Date = new Date()
): TrashPage<T> {
  const needle = foldText(params.query.trim());
  const matching = entries
    .filter((entry) => matchesTime(entry, params.time, now))
    .filter((entry) => needle === "" || foldText(entry.title).includes(needle))
    .sort((a, b) => compare(a, b, params.sort));

  const pageCount = Math.max(1, Math.ceil(matching.length / TRASH_PAGE_SIZE));
  const page = Math.min(Math.max(1, params.page), pageCount);
  const start = (page - 1) * TRASH_PAGE_SIZE;
  return {
    items: matching.slice(start, start + TRASH_PAGE_SIZE),
    total: matching.length,
    page,
    pageCount,
    matchingIds: matching.map((entry) => entry.id),
  };
}
