import React from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { getPageItems } from "@/lib/pagination";
import { cn } from "@/lib/utils";

interface PaginationProps {
  page: number;
  pageCount: number;
  total: number;
  onPageChange: (page: number) => void;
  /** Plural noun shown next to the total, e.g. "bản ghi". */
  noun?: string;
}

/**
 * Numbered pager: previous and next arrows around page numbers (first, last and the neighbours
 * of the current page), with the item total on the left.
 *
 * The current page carries ``aria-current="page"``; every button names its page for screen readers.
 *
 * @param props - Current page (1-based), page count, item total, noun and the page change handler.
 * @returns The navigation landmark.
 */
export function Pagination({ page, pageCount, total, onPageChange, noun = "bản ghi" }: PaginationProps) {
  return (
    <nav aria-label="Phân trang" className="flex flex-wrap items-center justify-between gap-3">
      <p className="text-[13px] text-ink-muted">
        {total} {noun}
      </p>
      <div className="flex items-center gap-1.5">
        <Button
          size="icon-sm"
          className="min-h-9 min-w-9"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          aria-label="Trang trước"
          title="Trang trước"
        >
          <ChevronLeft aria-hidden="true" className="h-4 w-4" />
        </Button>
        {getPageItems(page, pageCount).map((item, index) =>
          item === "gap" ? (
            <span key={`gap-${index}`} aria-hidden="true" className="px-1 text-[13px] text-ink-faint">
              ...
            </span>
          ) : (
            <button
              key={item}
              type="button"
              onClick={() => onPageChange(item)}
              aria-label={`Trang ${item}`}
              aria-current={item === page ? "page" : undefined}
              className={cn(
                "flex h-9 min-w-9 items-center justify-center rounded-full px-2 text-[13px] font-medium tabular-nums transition-colors",
                item === page ? "bg-ink text-white" : "text-ink-soft hover:bg-black/5 hover:text-ink"
              )}
            >
              {item}
            </button>
          )
        )}
        <Button
          size="icon-sm"
          className="min-h-9 min-w-9"
          disabled={page >= pageCount}
          onClick={() => onPageChange(page + 1)}
          aria-label="Trang sau"
          title="Trang sau"
        >
          <ChevronRight aria-hidden="true" className="h-4 w-4" />
        </Button>
      </div>
    </nav>
  );
}
