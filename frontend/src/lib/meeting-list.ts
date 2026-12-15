import { foldText } from "./text-fold.ts";
import { isProcessingStatus } from "./meeting-status.ts";
import type { Meeting } from "../types/api.ts";

export type StatusFilter = "all" | "ready" | "processing";
export type SortKey = "newest" | "oldest" | "title" | "duration";

export const PAGE_SIZES = [10] as const;
export const DEFAULT_PAGE_SIZE = 10;

/** Filter, sort and page requested through the URL of the meeting list. */
export interface ListParams {
  page: number;
  pageSize: number;
  query: string;
  status: StatusFilter;
  phase?: Meeting["phase"];
  tag?: string;
  sort: SortKey;
  /** True when the page parameter was present but not a positive integer. */
  invalidPage: boolean;
}

/** One page of the filtered list and the totals needed to render the pager. */
export interface ListPage {
  items: Meeting[];
  total: number;
  page: number;
  pageCount: number;
  invalidPage: boolean;
}

const STATUS_VALUES: readonly StatusFilter[] = ["all", "ready", "processing"];
export const MEETING_PHASES = ["draft", "scheduled", "live", "processing", "ready", "failed", "cancelled"] as const;
const SORT_VALUES: readonly SortKey[] = ["newest", "oldest", "title", "duration"];

/**
 * Read the list parameters from URL search params, tolerating garbage values.
 *
 * @param params - Read-only view of the URL search params.
 * @param storedPageSize - Page size remembered from an earlier visit, if any.
 * @returns Parameters with every field normalised to a valid value.
 */
export function parseListParams(
  params: { get(name: string): string | null },
  storedPageSize: number | null = null
): ListParams {
  const rawPage = params.get("page");
  const parsedPage = rawPage === null ? 1 : Number(rawPage);
  const validPage = Number.isInteger(parsedPage) && parsedPage >= 1;

  const rawSize = Number(params.get("size"));
  const fallbackSize = PAGE_SIZES.includes(storedPageSize as never) ? (storedPageSize as number) : DEFAULT_PAGE_SIZE;
  const pageSize = PAGE_SIZES.includes(rawSize as never) ? rawSize : fallbackSize;

  const status = params.get("status") as StatusFilter;
  const sort = params.get("sort") as SortKey;
  const phase = params.get("phase") as NonNullable<Meeting["phase"]>;
  const tag = params.get("tag")?.trim();
  return {
    page: validPage ? parsedPage : 1,
    pageSize,
    query: (params.get("q") ?? "").trim(),
    status: STATUS_VALUES.includes(status) ? status : "all",
    ...(MEETING_PHASES.includes(phase) ? { phase } : {}),
    ...(tag && /[a-z0-9]/i.test(foldText(tag)) ? { tag } : {}),
    sort: SORT_VALUES.includes(sort) ? sort : "newest",
    invalidPage: rawPage !== null && !validPage,
  };
}

/**
 * Serialise list parameters to a query string, omitting defaults to keep URLs short.
 *
 * @param params - Parameters to write.
 * @returns Query string without the leading question mark.
 */
export function listParamsToQuery(params: Omit<ListParams, "invalidPage">): string {
  const search = new URLSearchParams();
  if (params.query) search.set("q", params.query);
  if (params.status !== "all") search.set("status", params.status);
  if (params.phase) search.set("phase", params.phase);
  if (params.tag) search.set("tag", params.tag);
  if (params.sort !== "newest") search.set("sort", params.sort);
  if (params.pageSize !== DEFAULT_PAGE_SIZE) search.set("size", String(params.pageSize));
  if (params.page > 1) search.set("page", String(params.page));
  return search.toString();
}

const COMPARATORS: Record<SortKey, (a: Meeting, b: Meeting) => number> = {
  newest: (a, b) => b.created_at.localeCompare(a.created_at),
  oldest: (a, b) => a.created_at.localeCompare(b.created_at),
  title: (a, b) => a.title.localeCompare(b.title, "vi"),
  duration: (a, b) => (b.duration_seconds ?? 0) - (a.duration_seconds ?? 0),
};

/**
 * Filter, sort and slice meetings into one page.
 *
 * A page number past the end is clamped to the last page so a stale URL never shows an empty list.
 *
 * @param meetings - Every meeting of the user.
 * @param params - Normalised list parameters.
 * @returns The visible page with totals.
 */
export function buildListPage(meetings: readonly Meeting[], params: ListParams): ListPage {
  const needle = foldText(params.query);
  const filtered = meetings.filter((meeting) => {
    if (params.status === "ready" && meeting.status !== "ready") return false;
    if (params.status === "processing" && !isProcessingStatus(meeting.status)) return false;
    return !needle || foldText(meeting.title).includes(needle);
  });
  const sorted = [...filtered].sort(COMPARATORS[params.sort]);
  const pageCount = Math.max(1, Math.ceil(sorted.length / params.pageSize));
  const page = Math.min(params.page, pageCount);
  const start = (page - 1) * params.pageSize;
  return {
    items: sorted.slice(start, start + params.pageSize),
    total: sorted.length,
    page,
    pageCount,
    invalidPage: params.invalidPage || params.page > pageCount,
  };
}
