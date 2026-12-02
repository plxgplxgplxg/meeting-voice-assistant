import React from "react";
import { ArrowRight, Check, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { describePlanFeatures } from "@/lib/plan-display";
import { cn } from "@/lib/utils";
import type { Plan } from "@/types/api";

interface PlanCardProps {
  plan: Plan;
  isCurrent: boolean;
  isCheckingOut: boolean;
  onCheckout: (slug: string) => void;
}

const PRICE_FORMAT = new Intl.NumberFormat("vi-VN");

/**
 * One column of the pricing dialog: name, price, feature list and the purchase action.
 *
 * The Pro plan is emphasised with a black outline and a "most popular" tag.
 *
 * @param props - The plan, whether it is the user's plan, checkout state and handler.
 * @returns The plan card.
 */
export function PlanCard({ plan, isCurrent, isCheckingOut, onCheckout }: PlanCardProps) {
  const isPro = plan.slug === "pro";
  const isFree = plan.price_amount === 0;

  return (
    <div
      className={cn(
        "relative flex flex-col justify-between rounded-2xl bg-white p-6",
        isPro ? "shadow-[0_0_0_1.5px_#0f0f10]" : "shadow-hairline"
      )}
    >
      {isPro && (
        <span className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full bg-ink px-3 py-0.5 text-xs font-medium text-white">
          Phổ Biến Nhất
        </span>
      )}

      <div>
        <div className="mb-2 flex items-center justify-between gap-2">
          <h3 className="text-base font-medium text-ink">{plan.name}</h3>
          {isCurrent && <Badge>Đang Dùng</Badge>}
        </div>

        <p className="min-h-[40px] text-sm text-ink-muted">{plan.description}</p>

        <div className="mb-6 mt-4">
          <span className="text-3xl font-light tracking-tight text-ink">
            {plan.price_amount > 0 ? PRICE_FORMAT.format(plan.price_amount) : "0"}
          </span>
          <span className="ml-1 text-[13px] text-ink-muted">₫ / tháng</span>
        </div>

        <ul className="space-y-3 border-t border-line pt-4 text-sm">
          {describePlanFeatures(plan).map((line) => (
            <li
              key={line.label}
              className={cn("flex items-center gap-2 text-ink-soft", line.highlighted && "font-medium text-ink")}
            >
              {line.highlighted ? (
                <Sparkles aria-hidden="true" className="h-4 w-4 shrink-0 text-ink" />
              ) : (
                <Check aria-hidden="true" className="h-4 w-4 shrink-0 text-ink-muted" />
              )}
              <span>{line.label}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-8">
        {isCurrent ? (
          <Button variant="secondary" disabled className="w-full">
            Gói Hiện Tại
          </Button>
        ) : isFree ? (
          <Button variant="secondary" disabled className="w-full">
            Mặc Định
          </Button>
        ) : (
          <Button
            variant={isPro ? "primary" : "secondary"}
            onClick={() => onCheckout(plan.slug)}
            loading={isCheckingOut}
            className="w-full"
          >
            {!isCheckingOut && (
              <>
                <span>Thanh Toán VietQR</span>
                <ArrowRight aria-hidden="true" className="h-3.5 w-3.5" />
              </>
            )}
          </Button>
        )}
      </div>
    </div>
  );
}
