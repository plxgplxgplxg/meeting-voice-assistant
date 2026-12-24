import type { Metadata } from "next";
import { BillingPlans } from "@/components/billing/BillingPlans";

export const metadata: Metadata = { title: "Gói cước - VoiceAssistant" };

/** Current plan, minutes used this month and the plans on offer. */
export default function BillingPage() {
  return <BillingPlans />;
}
