import type { Metadata } from "next";
import { CheckoutPanel } from "@/components/billing/CheckoutPanel";

export const metadata: Metadata = { title: "Thanh toán - VoiceAssistant" };

/** Bank transfer page of the plan given in ``?plan=``. */
export default function CheckoutPage() {
  return <CheckoutPanel />;
}
