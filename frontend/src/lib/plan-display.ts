import type { Plan } from "../types/api";

/** Limits at or above this many minutes are legacy "unlimited" sentinels. */
const UNLIMITED_MINUTES_THRESHOLD = 10000;

const EXPORT_FORMAT_LABELS: Record<string, string> = {
  docx: "Word (.docx)",
  txt: "TXT",
  srt: "SRT",
  vtt: "VTT",
  json: "JSON",
};

export interface PlanFeatureLine {
  label: string;
  highlighted: boolean;
}

/**
 * Tell whether a plan's recording limit means "no limit".
 *
 * The API stores unlimited as ``0``; older clients and fallbacks used a very large number.
 *
 * @param limitMinutes - ``total_duration_limit_minutes`` of a plan or subscription.
 * @returns True when the plan has no recording cap.
 */
export function isUnlimitedMinutes(limitMinutes: number): boolean {
  return limitMinutes <= 0 || limitMinutes >= UNLIMITED_MINUTES_THRESHOLD;
}

/**
 * Read a count-style feature, which is either a number or the marker for "unlimited".
 *
 * @param value - Raw value from ``Plan.features``.
 * @returns The numeric limit, ``"unlimited"`` for any text marker, or null when absent.
 */
function readCountLimit(value: unknown): number | "unlimited" | null {
  if (typeof value === "number") return value;
  if (typeof value === "string") return "unlimited";
  return null;
}

/**
 * Build the feature list shown on a pricing card from what the plan really grants.
 *
 * Deriving the lines from the plan avoids advertising features (for example Word export)
 * that the backend refuses for that plan.
 *
 * @param plan - Plan returned by ``GET /plans``.
 * @returns Ordered lines; highlighted ones are paid-only capabilities.
 */
export function describePlanFeatures(plan: Plan): PlanFeatureLine[] {
  const { features } = plan;
  const lines: PlanFeatureLine[] = [];

  lines.push({
    label: isUnlimitedMinutes(plan.total_duration_limit_minutes)
      ? "Không giới hạn thời lượng họp"
      : `${plan.total_duration_limit_minutes} phút ghi âm / tháng`,
    highlighted: false,
  });

  const meetings = readCountLimit(features.max_meetings);
  if (meetings !== null) {
    lines.push({
      label: meetings === "unlimited" ? "Không giới hạn số cuộc họp" : `Tối đa ${meetings} cuộc họp`,
      highlighted: false,
    });
  }

  if (Array.isArray(features.export_formats) && features.export_formats.length > 0) {
    const formats = features.export_formats.map((format) =>
      typeof format === "string" ? (EXPORT_FORMAT_LABELS[format] ?? format.toUpperCase()) : String(format)
    );
    lines.push({ label: `Xuất ${formats.join(", ")}`, highlighted: false });
  }

  const questions = readCountLimit(features.rag_questions);
  if (questions !== null) {
    lines.push({
      label:
        questions === "unlimited"
          ? "Hỏi đáp với trợ lý không giới hạn"
          : `${questions} câu hỏi cho trợ lý / tháng`,
      highlighted: false,
    });
  }

  if (features.agent_tools === true) {
    lines.push({ label: "Trợ lý sửa transcript và tạo tài liệu", highlighted: true });
  }
  if (features.speaker_diarization === true) {
    lines.push({ label: "Phân tách người nói (Diarization)", highlighted: true });
  }

  return lines;
}

/**
 * Work out which export formats a plan allows.
 *
 * @param plans - Plans returned by ``GET /plans``, or undefined while loading.
 * @param planSlug - Slug of the plan in force (``free`` for guests), or undefined if unknown.
 * @returns The allowed formats, or null when unknown so callers leave every format enabled
 *   and let the backend decide.
 */
export function allowedExportFormats(
  plans: Plan[] | undefined,
  planSlug: string | undefined
): ReadonlySet<string> | null {
  if (!plans || !planSlug) return null;
  const formats = plans.find((plan) => plan.slug === planSlug)?.features.export_formats;
  if (!Array.isArray(formats)) return null;
  return new Set(formats.filter((format): format is string => typeof format === "string"));
}
