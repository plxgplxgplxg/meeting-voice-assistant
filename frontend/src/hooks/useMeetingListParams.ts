"use client";

import { useCallback, useMemo } from "react";
import { usePathname, useSearchParams } from "next/navigation";
import { listParamsToQuery, parseListParams, type ListParams } from "@/lib/meeting-list";

const PAGE_SIZE_KEY = "meeting_list_page_size";

type ListPatch = Partial<Omit<ListParams, "invalidPage">>;

function readStoredPageSize(): number | null {
  if (typeof window === "undefined") return null;
  const raw = Number(window.localStorage.getItem(PAGE_SIZE_KEY));
  return Number.isFinite(raw) && raw > 0 ? raw : null;
}

/**
 * Meeting list filters kept in the URL so a reload, a shared link and the Back button restore them.
 *
 * Changing any filter resets the page to 1. Typing updates the URL with ``replaceState`` (no history
 * entry per keystroke, no network request); changing page or other filters pushes a history entry.
 *
 * @returns Normalised parameters and an ``update`` function taking a partial change.
 */
export function useMeetingListParams(): {
  params: ListParams;
  update: (patch: ListPatch, options?: { replace?: boolean }) => void;
} {
  const searchParams = useSearchParams();
  const pathname = usePathname();
  const serialized = searchParams.toString();

  const params = useMemo(
    () => parseListParams(new URLSearchParams(serialized), readStoredPageSize()),
    [serialized]
  );

  const update = useCallback(
    (patch: ListPatch, options: { replace?: boolean } = {}): void => {
      const { invalidPage: _ignored, ...current } = params;
      const resetsPage = patch.page === undefined;
      const next = { ...current, ...patch, page: resetsPage ? 1 : patch.page ?? 1 };
      if (patch.pageSize !== undefined) window.localStorage.setItem(PAGE_SIZE_KEY, String(patch.pageSize));
      const query = listParamsToQuery(next);
      const url = query ? `${pathname}?${query}` : pathname;
      if (options.replace) window.history.replaceState(null, "", url);
      else window.history.pushState(null, "", url);
    },
    [params, pathname]
  );

  return { params, update };
}
