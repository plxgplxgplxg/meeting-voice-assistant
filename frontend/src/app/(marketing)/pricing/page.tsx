import type { Metadata } from "next";
import React from "react";
import { CtaBanner } from "@/components/landing/CtaBanner";
import { FaqSection } from "@/components/landing/FaqSection";
import { PricingSection } from "@/components/landing/PricingSection";

export const metadata: Metadata = {
  title: "Bảng giá - VoiceAssistant",
  description: "So sánh gói Miễn Phí, Chuyên Nghiệp và Doanh Nghiệp của VoiceAssistant. Thanh toán qua VietQR.",
};

/**
 * Standalone pricing page at ``/pricing``, open to signed-in and signed-out visitors alike.
 *
 * @returns Pricing, FAQ and closing call to action.
 */
export default function PricingPage() {
  return (
    <>
      <div className="pt-6 sm:pt-12">
        <PricingSection asPageTitle />
      </div>
      <FaqSection />
      <CtaBanner />
    </>
  );
}
