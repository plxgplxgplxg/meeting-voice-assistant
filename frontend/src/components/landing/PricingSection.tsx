"use client";

import React from "react";
import Link from "next/link";
import { Check, Sparkles } from "lucide-react";
import { buttonStyles } from "@/components/ui/Button";
import { usePlans } from "@/hooks/useSubscription";
import { useAuth } from "@/lib/auth-context";
import { HOME_PATH } from "@/lib/auth-redirect";
import { formatLandingPrice, resolveLandingPlans } from "@/lib/landing-plans";
import { describePlanFeatures } from "@/lib/plan-display";
import { cn } from "@/lib/utils";
import type { Plan } from "@/types/api";
import { SectionHeading } from "./SectionHeading";

function LandingPlanCard({ plan }: { plan: Plan }) {
  const isFeatured = plan.slug === "pro";
  const isFree = Number(plan.price_amount) <= 0;
  const { user } = useAuth();

  return (
    <article
      className={cn(
        "relative flex flex-col rounded-2xl bg-white p-5 sm:rounded-3xl sm:p-7",
        isFeatured ? "shadow-[0_0_0_1.5px_#0f0f10]" : "shadow-hairline"
      )}
    >
      {isFeatured && (
        <span className="absolute -top-3 left-5 rounded-full bg-ink px-3 py-0.5 text-[11px] font-medium text-white sm:left-7 sm:text-xs">
          Phổ Biến Nhất
        </span>
      )}
      <h3 className="text-[17px] font-medium tracking-tight sm:text-lg">{plan.name}</h3>
      <p className="mt-1.5 sm:min-h-[40px] text-[13px] text-ink-muted sm:text-sm">{plan.description}</p>
      <p className="mt-4">
        <span className="text-[32px] font-light tracking-tight sm:text-4xl">{formatLandingPrice(plan.price_amount)}</span>
        <span className="ml-1 text-[13px] text-ink-muted">₫ / tháng</span>
      </p>
      <ul className="mt-5 flex-1 space-y-2.5 border-t border-line pt-5 text-[13px] sm:text-sm">
        {describePlanFeatures(plan).map((line) => (
          <li key={line.label} className={cn("flex items-start gap-2 text-ink-soft", line.highlighted && "font-medium text-ink")}>
            {line.highlighted ? (
              <Sparkles aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
            ) : (
              <Check aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-ink-muted" />
            )}
            <span>{line.label}</span>
          </li>
        ))}
      </ul>
      <Link
        href={user ? HOME_PATH : "/register"}
        className={buttonStyles({ variant: isFeatured ? "primary" : "secondary", size: "lg", className: "mt-6 w-full" })}
      >
        {user ? "Mở ứng dụng" : isFree ? "Bắt đầu miễn phí" : "Dùng thử và nâng cấp"}
      </Link>
    </article>
  );
}

/**
 * Pricing section fed by the public plans API, with a static fallback while it loads or fails.
 *
 * Payment happens inside the app, so every card leads to registration, or to the app for a signed-in visitor.
 *
 * @param props - ``asPageTitle`` renders the heading as ``h1`` on the standalone pricing page.
 * @returns The pricing section, anchored at ``#pricing``.
 */
export function PricingSection({ asPageTitle = false }: { asPageTitle?: boolean }) {
  const plansQuery = usePlans(true);
  const plans = resolveLandingPlans(plansQuery.data);

  return (
    <section id="pricing" className="scroll-mt-16 px-4 py-14 sm:px-6 sm:py-24">
      <div className="mx-auto max-w-6xl">
        <SectionHeading
          as={asPageTitle ? "h1" : "h2"}
          eyebrow="Bảng giá"
          title="Bắt đầu miễn phí, nâng cấp khi cần"
          description="Thanh toán qua VietQR, hủy bất cứ lúc nào."
        />
        <div className="mx-auto mt-9 grid max-w-md gap-4 sm:mt-14 lg:max-w-none lg:grid-cols-3">
          {plans.map((plan) => (
            <LandingPlanCard key={plan.slug} plan={plan} />
          ))}
        </div>
      </div>
    </section>
  );
}
