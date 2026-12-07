import type { Plan } from "../types/api";

const PRICE_FORMAT = new Intl.NumberFormat("vi-VN");

/** Plans shown on the landing page while the public API is loading or unreachable. */
export const FALLBACK_PLANS: readonly Plan[] = [
  {
    id: "fallback-free",
    slug: "free",
    name: "Gói Miễn Phí",
    description: "Trải nghiệm trợ lý bản ghi với thời lượng cơ bản.",
    price_amount: 0,
    currency: "VND",
    billing_interval: "month",
    total_duration_limit_minutes: 60,
    features: { max_meetings: 5, export_formats: ["txt", "json"], rag_questions: 20 },
    is_default: true,
    is_active: true,
  },
  {
    id: "fallback-pro",
    slug: "pro",
    name: "Gói Chuyên Nghiệp",
    description: "Dành cho chuyên viên và nhóm làm việc thường xuyên họp trực tuyến.",
    price_amount: 99000,
    currency: "VND",
    billing_interval: "month",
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
    id: "fallback-business",
    slug: "business",
    name: "Gói Doanh Nghiệp",
    description: "Toàn bộ tính năng cao cấp không giới hạn thời lượng.",
    price_amount: 299000,
    currency: "VND",
    billing_interval: "month",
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

/**
 * Choose the plans the landing page displays.
 *
 * The public ``GET /plans`` response wins so prices never drift from the real catalogue;
 * the static list only covers loading and failure, so the section is never empty.
 *
 * @param apiPlans - Plans returned by the API, or undefined while loading or on error.
 * @returns Active plans ordered from cheapest to most expensive.
 */
export function resolveLandingPlans(apiPlans: readonly Plan[] | undefined): Plan[] {
  const active = (apiPlans ?? []).filter((plan) => plan.is_active);
  const source = active.length > 0 ? active : FALLBACK_PLANS;
  return [...source].sort((a, b) => Number(a.price_amount) - Number(b.price_amount));
}

/**
 * Format a plan price for a pricing card.
 *
 * @param amount - Monthly price in VND; the API may send it as a numeric string.
 * @returns ``0`` for a free plan, otherwise the grouped amount such as ``99.000``.
 */
export function formatLandingPrice(amount: number | string): string {
  const value = Number(amount);
  return value > 0 ? PRICE_FORMAT.format(value) : "0";
}
