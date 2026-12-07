import React from "react";
import { Card } from "@/components/ui/Card";

const ROWS = 6;

/**
 * Placeholder rows shown while the meeting list loads, so the page keeps its shape and
 * never flashes the empty state.
 *
 * @returns A busy region of pulsing rows.
 */
export function MeetingListSkeleton() {
  return (
    <Card padded={false} className="overflow-hidden">
      <div role="status" aria-busy="true" aria-label="Đang tải danh sách bản ghi" className="divide-y divide-line">
        {Array.from({ length: ROWS }, (_, index) => (
          <div key={index} data-skeleton className="flex animate-pulse items-center gap-4 px-4 py-3.5">
            <span className="h-9 w-9 shrink-0 rounded-lg bg-surface" />
            <div className="min-w-0 flex-1 space-y-2">
              <span className="block h-3.5 w-1/3 rounded bg-surface" />
              <span className="block h-3 w-16 rounded bg-surface" />
            </div>
            <span className="hidden h-5 w-16 rounded-full bg-surface sm:block" />
            <span className="hidden h-3.5 w-32 rounded bg-surface sm:block" />
          </div>
        ))}
      </div>
    </Card>
  );
}
