"use client";

import React from "react";
import Link from "next/link";
import { useSubscription } from "@/hooks/useSubscription";
import { useAuth } from "@/lib/auth-context";
import { isUnlimitedMinutes } from "@/lib/plan-display";
import { cn } from "@/lib/utils";

const LOW_MINUTES = 10;

/**
 * Header chip with the minutes used this month; opens the billing page.
 *
 * @returns The chip, or null for guests, on unlimited plans and while the subscription loads.
 */
export function QuotaBadge() {
  const { user } = useAuth();
  const { data: quota } = useSubscription();

  if (!user || !quota || isUnlimitedMinutes(quota.total_duration_limit_minutes)) return null;
  const isLow = quota.remaining_duration_minutes <= LOW_MINUTES;

  return (
    <Link
      href="/settings/billing"
      title={quota.plan_name}
      data-quota-state={isLow ? "low" : "ok"}
      className={cn(
        "flex h-9 items-center whitespace-nowrap rounded-full px-3 text-[13px] tabular-nums hover:bg-black/5",
        isLow ? "font-medium text-warning-ink" : "text-ink-muted"
      )}
    >
      {Math.round(quota.used_duration_minutes)}/{quota.total_duration_limit_minutes} phút
    </Link>
  );
}
