"use client";

import React from "react";
import { PlanCard } from "./PlanCard";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { PageSpinner } from "@/components/ui/Spinner";
import { usePlans, useSubscription } from "@/hooks/useSubscription";
import { getErrorMessage } from "@/lib/api";
import { isUnlimitedMinutes } from "@/lib/plan-display";

/**
 * Billing settings: the plan in use with its monthly minutes, then every plan side by side.
 *
 * @returns The tab body.
 */
export function BillingPlans() {
  const plans = usePlans(true);
  const subscription = useSubscription();
  const current = subscription.data;

  if (plans.isLoading || subscription.isLoading) return <PageSpinner className="py-16" />;
  if (plans.isError || subscription.isError || !current) {
    return (
      <Alert action={<Button size="sm" onClick={() => { void plans.refetch(); void subscription.refetch(); }}>Thử lại</Button>}>
        {getErrorMessage(plans.error ?? subscription.error, "Không tải được gói cước.")}
      </Alert>
    );
  }

  const unlimited = isUnlimitedMinutes(current.total_duration_limit_minutes);
  const used = Math.round(current.used_duration_minutes);
  const currentPrice = plans.data?.find((plan) => plan.slug === current.plan_slug)?.price_amount ?? 0;

  return (
    <div className="space-y-6">
      <Card className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-base font-medium text-ink">{current.plan_name}</h2>
          <span className="text-sm tabular-nums text-ink-muted">
            {unlimited ? `Đã dùng ${used} phút` : `${used}/${current.total_duration_limit_minutes} phút`}
          </span>
        </div>
        {!unlimited && (
          <ProgressBar percent={Math.min(100, (used / current.total_duration_limit_minutes) * 100)} label="Số phút đã dùng" />
        )}
        {currentPrice > 0 && current.current_period_end && (
          <p className="text-sm text-ink-muted">Hết hạn {new Date(current.current_period_end).toLocaleDateString("vi-VN")}</p>
        )}
      </Card>

      <div className="grid gap-4 md:grid-cols-3">
        {plans.data?.map((plan) => (
          <PlanCard key={plan.slug} plan={plan} isCurrent={plan.slug === current.plan_slug} isUpgrade={plan.price_amount > currentPrice} />
        ))}
      </div>
    </div>
  );
}
