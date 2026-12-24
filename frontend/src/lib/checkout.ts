import type { CheckoutDetails } from "../types/api";

/** Leave time to finish a transfer: an order this close to expiring is not reused. */
const REUSE_MARGIN_MS = 60_000;

/**
 * Decode an order saved in the browser, ignoring malformed or nearly expired ones.
 *
 * @param raw - Stored JSON, or null when nothing was saved.
 * @param now - Current time in milliseconds.
 * @returns The order, or null when a new one must be created.
 */
export function readPendingOrder(raw: string | null, now: number): CheckoutDetails | null {
  if (!raw) return null;
  try {
    const order = JSON.parse(raw) as CheckoutDetails;
    return Date.parse(order.expires_at) - now > REUSE_MARGIN_MS ? order : null;
  } catch {
    return null;
  }
}

/**
 * Whole seconds left before an order expires.
 *
 * @param expiresAt - ISO time at which the order expires.
 * @param now - Current time in milliseconds.
 * @returns Seconds left, never negative.
 */
export function secondsLeft(expiresAt: string, now: number): number {
  return Math.max(0, Math.ceil((Date.parse(expiresAt) - now) / 1000));
}

/** Format seconds as ``m:ss`` for the payment countdown. */
export function formatCountdown(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}
