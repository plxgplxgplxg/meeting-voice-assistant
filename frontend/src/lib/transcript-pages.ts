/** Speaker turns shown per page of the transcript. */
export const TRANSCRIPT_PAGE_SIZE = 40;

/**
 * Number of pages needed for ``total`` items; an empty list still has one (empty) page.
 *
 * @param total - Number of items.
 * @param size - Items per page.
 * @returns At least 1.
 */
export function pageCountFor(total: number, size = TRANSCRIPT_PAGE_SIZE): number {
  return Math.max(1, Math.ceil(total / size));
}

/**
 * Keep a page number inside the valid range.
 *
 * @param page - Requested page, 1-based.
 * @param pageCount - Number of pages.
 * @returns A page from 1 to ``pageCount``.
 */
export function clampPage(page: number, pageCount: number): number {
  if (!Number.isFinite(page)) return 1;
  return Math.min(Math.max(Math.trunc(page), 1), pageCount);
}

/**
 * Page that holds the item at a zero-based position.
 *
 * @param index - Position in the full list.
 * @param size - Items per page.
 * @returns The 1-based page number.
 */
export function pageOfIndex(index: number, size = TRANSCRIPT_PAGE_SIZE): number {
  return Math.floor(Math.max(index, 0) / size) + 1;
}

/**
 * The items of one page.
 *
 * @param items - The full list.
 * @param page - 1-based page (clamped to the valid range).
 * @param size - Items per page.
 * @returns The slice for that page.
 */
export function pageSlice<T>(items: readonly T[], page: number, size = TRANSCRIPT_PAGE_SIZE): T[] {
  const current = clampPage(page, pageCountFor(items.length, size));
  return items.slice((current - 1) * size, current * size);
}
