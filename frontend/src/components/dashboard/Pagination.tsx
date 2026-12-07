import React from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/Button";

interface PaginationProps {
  page: number;
  pageCount: number;
  total: number;
  onPageChange: (page: number) => void;
}

/**
 * Previous / next pager with a "Trang x/y" indicator and the total number of items.
 *
 * The indicator is an ``aria-live`` region so a page change is announced, and the current
 * position is exposed with ``aria-current="page"``.
 *
 * @param props - Current page (1-based), page count, item total and the page change handler.
 * @returns The navigation landmark.
 */
export function Pagination({ page, pageCount, total, onPageChange }: PaginationProps) {
  return (
    <nav aria-label="Phân trang" className="flex flex-wrap items-center justify-between gap-3">
      <p className="text-[13px] text-ink-muted">{total} bản ghi</p>
      <div className="flex items-center gap-2">
        <Button size="sm" className="min-h-11 sm:min-h-8" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          <ChevronLeft aria-hidden="true" className="h-4 w-4" />
          <span>Trước</span>
        </Button>
        <span aria-live="polite" aria-current="page" className="min-w-20 text-center text-[13px] font-medium tabular-nums text-ink">
          Trang {page}/{pageCount}
        </span>
        <Button size="sm" className="min-h-11 sm:min-h-8" disabled={page >= pageCount} onClick={() => onPageChange(page + 1)}>
          <span>Sau</span>
          <ChevronRight aria-hidden="true" className="h-4 w-4" />
        </Button>
      </div>
    </nav>
  );
}
