"use client";

import React, { useState } from "react";
import { Zap } from "lucide-react";
import { useSubscription } from "@/hooks/useSubscription";
import { useAuth } from "@/lib/auth-context";
import { isUnlimitedMinutes } from "@/lib/plan-display";
import { cn } from "@/lib/utils";
import type { Subscription } from "@/types/api";
import { PricingModal } from "./PricingModal";

const FREE_PLAN_FALLBACK: Subscription = {
  id: "fallback",
  plan_slug: "free",
  plan_name: "Gói Miễn Phí",
  status: "active",
  current_period_end: "",
  total_duration_limit_minutes: 60,
  used_duration_minutes: 0,
  remaining_duration_minutes: 60,
};

/**
 * Header chip with the plan name and the minutes used; opens the pricing dialog.
 *
 * @returns The chip, or null for guests and while the subscription loads.
 */
export function QuotaBadge() {
  const { user } = useAuth();
  const subscription = useSubscription();
  const [isPricingOpen, setIsPricingOpen] = useState(false);

  const quota =
    subscription.data ?? (subscription.isError ? FREE_PLAN_FALLBACK : null);

  if (!user || !quota) return null;

  const isUnlimited = isUnlimitedMinutes(quota.total_duration_limit_minutes);
  const isLow = !isUnlimited && quota.remaining_duration_minutes <= 10;

  return (
    <>
      <button
        type="button"
        onClick={() => setIsPricingOpen(true)}
        title="Bảng giá"
        data-quota-state={isUnlimited ? "unlimited" : isLow ? "low" : "ok"}
        className="flex h-9 shrink-0 items-center gap-2 whitespace-nowrap rounded-full bg-white px-3 text-left shadow-hairline transition-shadow hover:bg-surface hover:shadow-hairline-hover"
      >
        <Zap
          aria-hidden="true"
          className={cn(
            "h-3.5 w-3.5 fill-current",
            isUnlimited ? "text-info" : isLow ? "text-warning" : "text-success"
          )}
        />
        <span className="hidden text-[13px] font-medium text-ink sm:block">{quota.plan_name}</span>
        <span className="text-[13px] text-ink-muted">
          {isUnlimited ? (
            <span>Không giới hạn</span>
          ) : (
            <span>
              {Math.round(quota.used_duration_minutes)}/
              {quota.total_duration_limit_minutes} phút
            </span>
          )}
        </span>
      </button>

      {isPricingOpen && (
        <PricingModal
          isOpen
          onClose={() => setIsPricingOpen(false)}
          currentPlanSlug={quota.plan_slug}
        />
      )}
    </>
  );
}
