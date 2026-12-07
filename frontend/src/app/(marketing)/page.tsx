import type { Metadata } from "next";
import React from "react";
import { CtaBanner } from "@/components/landing/CtaBanner";
import { FaqSection } from "@/components/landing/FaqSection";
import { FeatureSection } from "@/components/landing/FeatureSection";
import { Hero } from "@/components/landing/Hero";
import { HowItWorks } from "@/components/landing/HowItWorks";
import { PricingSection } from "@/components/landing/PricingSection";
import { SignedInRedirect } from "@/components/landing/SignedInRedirect";

export const metadata: Metadata = {
  title: "VoiceAssistant - Phiên âm, tóm tắt và trợ lý cho cuộc họp tiếng Việt",
  description:
    "Phiên âm tiếng Việt theo người nói, tóm tắt việc cần làm, trợ lý AI chỉnh sửa transcript có duyệt, chia sẻ theo dự án và xuất Word.",
};

/**
 * Public landing page at ``/``; signed-in visitors are forwarded to their meetings.
 *
 * @returns The landing sections in reading order.
 */
export default function LandingPage() {
  return (
    <>
      <SignedInRedirect />
      <Hero />
      <FeatureSection />
      <HowItWorks />
      <PricingSection />
      <FaqSection />
      <CtaBanner />
    </>
  );
}
