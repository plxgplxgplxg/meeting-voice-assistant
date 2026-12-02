"use client";

import React, { useState } from "react";
import { X, Check, Sparkles, ArrowRight, AlertCircle, Loader2 } from "lucide-react";
import { useCheckout, usePlans } from "@/hooks/useSubscription";
import { ModalPortal } from "@/components/ui/ModalPortal";
import { getErrorMessage } from "@/lib/api";
import { describePlanFeatures } from "@/lib/plan-display";
import type { CheckoutDetails, Plan } from "@/types/api";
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
  const loading = plansQuery.isLoading;
  const checkingOutSlug = checkout.isPending ? checkout.variables : null;

  const handleCheckout = (slug: string): void => {
    checkout.mutate(slug, { onSuccess: setCheckoutData });
  };

  if (!isOpen) return null;

  return (
    <>
      <ModalPortal onClose={onClose}>
        <div
          className="fixed inset-0 z-40 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-in fade-in"
          onClick={(event) => {
            if (event.target === event.currentTarget) onClose();
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="pricing-modal-title"
            className="bg-white rounded-3xl max-w-4xl w-full border border-slate-200 shadow-2xl overflow-hidden max-h-[90vh] flex flex-col"
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between px-8 py-5 border-b border-slate-100">
              <div>
                <h2 id="pricing-modal-title" className="text-xl font-bold text-slate-900">
                  Bảng Giá
                </h2>
              </div>
              <button
                onClick={onClose}
                aria-label="Đóng"
                className="p-1.5 rounded-xl text-slate-500 hover:text-slate-800 hover:bg-slate-100 transition"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Plans Grid */}
            <div className="p-8 overflow-y-auto">
              {checkout.isError && (
                <div className="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 flex items-center gap-2 text-sm text-rose-800">
                  <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
                  <span>
                    {getErrorMessage(checkout.error, "Không thể tạo mã QR thanh toán.")}
                  </span>
                </div>
              )}

              {loading ? (
                <div className="py-20 flex justify-center items-center">
                  <Loader2 className="w-6 h-6 animate-spin text-emerald-600" />
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  {plans.map((p) => {
                    const isCurrent = currentPlanSlug === p.slug;
                    const isPro = p.slug === "pro";
                    const isFree = p.price_amount === 0;

                    return (
                      <div
                        key={p.slug}
                        className={`relative flex flex-col justify-between p-6 rounded-2xl border transition-all ${
                          isPro
                            ? "border-emerald-500 shadow-md ring-2 ring-emerald-500/10 bg-emerald-50/20"
                            : "border-slate-200 hover:border-slate-300 bg-white"
                        }`}
                      >
                        {isPro && (
                          <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 rounded-full bg-emerald-600 text-white text-xs font-bold uppercase tracking-wider shadow-sm">
                            Phổ Biến Nhất
                          </div>
                        )}

                        <div>
                          <div className="flex items-center justify-between mb-2">
                            <h3 className="text-base font-bold text-slate-900">
                              {p.name}
                            </h3>
                            {isCurrent && (
                              <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-slate-100 text-slate-700">
                                Đang Dùng
                              </span>
                            )}
                          </div>

                          <p className="text-sm text-slate-600 min-h-[32px]">
                            {p.description}
                          </p>

                          <div className="mt-4 mb-6">
                            <span className="text-3xl font-extrabold text-slate-900">
                              {p.price_amount > 0
                                ? new Intl.NumberFormat("vi-VN").format(
                                    p.price_amount
                                  )
                                : "0"}
                            </span>
                            <span className="text-xs font-semibold text-slate-500 ml-1">
                              ₫ / tháng
                            </span>
                          </div>

                          <div className="space-y-3 pt-4 border-t border-slate-100 text-xs">
                            {describePlanFeatures(p).map((line) => (
                              <div
                                key={line.label}
                                className={`flex items-center gap-2 text-slate-700 ${
                                  line.highlighted ? "font-medium" : ""
                                }`}
                              >
                                {line.highlighted ? (
                                  <Sparkles className="w-4 h-4 text-emerald-600 shrink-0" />
                                ) : (
                                  <Check className="w-4 h-4 text-emerald-600 shrink-0" />
                                )}
                                <span>{line.label}</span>
                              </div>
                            ))}
                          </div>
                        </div>

                        <div className="mt-8 pt-4">
                          {isCurrent ? (
                            <button
                              disabled
                              className="w-full py-2.5 rounded-xl text-xs font-bold bg-slate-100 text-slate-500 cursor-not-allowed"
                            >
                              Gói Hiện Tại
                            </button>
                          ) : isFree ? (
                            <button
                              disabled
                              className="w-full py-2.5 rounded-xl text-xs font-bold border border-slate-200 text-slate-500"
                            >
                              Mặc Định
                            </button>
                          ) : (
                            <button
                              onClick={() => handleCheckout(p.slug)}
                              disabled={checkingOutSlug === p.slug}
                              className={`w-full py-2.5 rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition ${
                                isPro
                                  ? "bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm"
                                  : "bg-slate-900 hover:bg-slate-800 text-white"
                              }`}
                            >
                              {checkingOutSlug === p.slug ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                              ) : (
                                <>
                                  <span>Thanh Toán VietQR</span>
                                  <ArrowRight className="w-3.5 h-3.5" />
                                </>
                              )}
                            </button>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      </ModalPortal>

      <VietQRModal
        isOpen={checkoutData !== null}
        onClose={() => setCheckoutData(null)}
        checkout={checkoutData}
      />
    </>
  );
}
