import React from "react";
import Link from "next/link";
import { Check } from "lucide-react";
import { buttonStyles } from "@/components/ui/Button";
import { describePlanFeatures } from "@/lib/plan-display";
import { cn } from "@/lib/utils";
import type { Plan } from "@/types/api";

interface PlanCardProps {
  plan: Plan;
  isCurrent: boolean;
  /** Whether the plan costs more than the one in use; only those can be bought. */
  isUpgrade: boolean;
}

const PRICE_FORMAT = new Intl.NumberFormat("vi-VN");

/**
 * One plan of the billing page: name, price, what it grants and the upgrade link.
 *
 * @param props - The plan, whether it is in use and whether it is an upgrade.
 * @returns The plan card.
 */
export function PlanCard({ plan, isCurrent, isUpgrade }: PlanCardProps) {
  return (
    <article className={cn("flex flex-col rounded-2xl bg-white p-5", isCurrent ? "shadow-[0_0_0_1.5px_#0f0f10]" : "shadow-hairline")}>
      <h3 className="text-sm font-medium text-ink">{plan.name}</h3>
      <p className="mt-2">
        <span className="text-2xl font-medium tracking-tight text-ink">{PRICE_FORMAT.format(plan.price_amount)}₫</span>
        <span className="text-[13px] text-ink-muted">/tháng</span>
      </p>
      <ul className="mt-4 flex-1 space-y-2 text-[13px] text-ink-soft">
        {describePlanFeatures(plan).map((line) => (
          <li key={line.label} className="flex items-start gap-2">
            <Check aria-hidden="true" className="mt-0.5 h-3.5 w-3.5 shrink-0 text-ink-muted" />
            {line.label}
          </li>
        ))}
      </ul>
      <div className="mt-5 flex h-9 items-center">
        {isCurrent ? (
          <p className="w-full text-center text-sm text-ink-muted">Đang dùng</p>
        ) : isUpgrade ? (
          <Link href={`/checkout?plan=${encodeURIComponent(plan.slug)}`} className={buttonStyles({ variant: "primary", className: "w-full" })}>
            Nâng cấp
          </Link>
        ) : null}
      </div>
    </article>
  );
}
