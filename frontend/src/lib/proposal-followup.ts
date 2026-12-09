import type { AgentAction } from "@/types/api";
import { formatDuration } from "./utils.ts";

/** A stretch of transcript a proofreading pass could not check, as stored on the proposal. */
export interface UncheckedRange {
  from_time: number;
  to_time: number;
  segments: number;
  normalize: boolean;
}

/**
 * Read the unchecked ranges stored on an applied proofreading proposal.
 *
 * @param action - A decided proposal.
 * @returns The ranges, or an empty list when the proposal covered everything.
 */
export function uncheckedRanges(action: Pick<AgentAction, "preview">): UncheckedRange[] {
  const raw = (action.preview as { unchecked_ranges?: UncheckedRange[] }).unchecked_ranges;
  return Array.isArray(raw) ? raw : [];
}

/**
 * Label a range for a button, for example ``12:30 - 25:00``.
 *
 * @param range - The unchecked range.
 * @returns Start and end as clock times.
 */
export function describeRange(range: UncheckedRange): string {
  return `${formatDuration(range.from_time)} - ${formatDuration(range.to_time)}`;
}

/**
 * Build the message that asks the assistant to check one range again.
 *
 * The range is written both as clock times and as seconds so the assistant can pass exact
 * ``from_time`` and ``to_time`` values to its proofreading tool.
 *
 * @param range - The range to continue with.
 * @returns The user message to send.
 */
export function buildContinueMessage(range: UncheckedRange): string {
  const task = range.normalize ? "Chuẩn hóa dấu câu, chính tả" : "Soát chính tả";
  const from = Math.floor(range.from_time);
  const to = Math.ceil(range.to_time);
  return `${task} tiếp đoạn từ ${formatDuration(range.from_time)} đến ${formatDuration(range.to_time)} (từ giây ${from} đến giây ${to}).`;
}
