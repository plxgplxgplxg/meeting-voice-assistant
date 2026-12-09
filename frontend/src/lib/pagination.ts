export type PageItem = number | "gap";

/**
 * Page numbers to show in a numbered pager: the first and last page and the neighbours of the
 * current one, with a gap marker where pages are skipped.
 *
 * @param page - Current page, 1-based.
 * @param pageCount - Total number of pages.
 * @returns Page numbers in order, with ``"gap"`` standing for a run of hidden pages.
 */
export function getPageItems(page: number, pageCount: number): PageItem[] {
  const shown = Array.from({ length: pageCount }, (_, index) => index + 1).filter(
    (item) => item === 1 || item === pageCount || Math.abs(item - page) <= 1
  );
  const items: PageItem[] = [];
  shown.forEach((item, index) => {
    const previous = shown[index - 1];
    if (previous !== undefined && item - previous > 1) items.push("gap");
    items.push(item);
  });
  return items;
}
