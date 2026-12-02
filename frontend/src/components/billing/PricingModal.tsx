"use client";

import React, { useState } from "react";
import { useCheckout, usePlans } from "@/hooks/useSubscription";
import { Alert } from "@/components/ui/Alert";
import { Modal } from "@/components/ui/Modal";
import { PageSpinner } from "@/components/ui/Spinner";
import { getErrorMessage } from "@/lib/api";
import type { CheckoutDetails, Plan } from "@/types/api";
import { PlanCard } from "./PlanCard";
import { VietQRModal } from "./VietQRModal";

interface PricingModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentPlanSlug?: string;
}

const FALLBACK_PLANS: Plan[] = [
  {
    id: "1",
    slug: "free",
    name: "Gói Miễn Phí",
    description: "Trải nghiệm trợ lý cuộc họp với thời lượng cơ bản.",
    price_amount: 0,
    currency: "VND",
    billing_interval: "monthly",
    total_duration_limit_minutes: 60,
    features: {
      max_meetings: 5,
      export_formats: ["txt", "json"],
      rag_questions: 20,
      agent_tools: false,
    },
    is_default: true,
    is_active: true,
  },
  {
    id: "2",
    slug: "pro",
    name: "Gói Chuyên Nghiệp",
    description: "Dành cho chuyên viên và nhóm làm việc thường xuyên họp trực tuyến.",
    price_amount: 99000,
    currency: "VND",
    billing_interval: "monthly",
    total_duration_limit_minutes: 600,
    features: {
      max_meetings: "unlimited",
      export_formats: ["docx", "txt", "srt", "vtt", "json"],
      rag_questions: "unlimited",
      agent_tools: true,
      speaker_diarization: true,
    },
    is_default: false,
    is_active: true,
  },
  {
    id: "3",
    slug: "business",
    name: "Gói Doanh Nghiệp",
    description: "Toàn bộ tính năng cao cấp không giới hạn thời lượng.",
    price_amount: 299000,
    currency: "VND",
    billing_interval: "monthly",
    total_duration_limit_minutes: 0,
    features: {
      max_meetings: "unlimited",
      export_formats: ["docx", "txt", "srt", "vtt", "json"],
      rag_questions: "unlimited",
      agent_tools: true,
      speaker_diarization: true,
    },
    is_default: false,
    is_active: true,
  },
];

export function PricingModal({
  isOpen,
  onClose,
  currentPlanSlug = "free",
}: PricingModalProps) {
  const plansQuery = usePlans(isOpen);
  const checkout = useCheckout();
  const [checkoutData, setCheckoutData] = useState<CheckoutDetails | null>(null);

  const plans = plansQuery.data ?? (plansQuery.isError ? FALLBACK_PLANS : []);
  const checkingOutSlug = checkout.isPending ? checkout.variables : null;

  const handleCheckout = (slug: string): void => {
    checkout.mutate(slug, { onSuccess: setCheckoutData });
  };

  if (!isOpen) return null;

  return (
    <>
      <Modal title="Bảng Giá" size="xl" onClose={onClose}>
        <div className="space-y-4 pt-2">
          {checkout.isError && (
            <Alert>{getErrorMessage(checkout.error, "Không thể tạo mã QR thanh toán.")}</Alert>
          )}

          {plansQuery.isLoading ? (
            <PageSpinner />
          ) : (
            <div className="grid grid-cols-1 gap-5 pt-3 md:grid-cols-3">
              {plans.map((plan) => (
                <PlanCard
                  key={plan.slug}
                  plan={plan}
                  isCurrent={currentPlanSlug === plan.slug}
                  isCheckingOut={checkingOutSlug === plan.slug}
                  onCheckout={handleCheckout}
                />
              ))}
            </div>
          )}
        </div>
      </Modal>

      <VietQRModal
        isOpen={checkoutData !== null}
        onClose={() => setCheckoutData(null)}
        checkout={checkoutData}
      />
    </>
  );
}
