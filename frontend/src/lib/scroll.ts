export const NEAR_BOTTOM_PX = 96;

/**
 * Whether a scroll container is at, or close enough to, its end that new content should keep it pinned.
 *
 * @param metrics - ``scrollHeight``, ``scrollTop`` and ``clientHeight`` of the container.
 * @param threshold - Distance from the end, in pixels, still counted as the end.
 * @returns True when the reader has not scrolled away from the end.
 */
export function isNearBottom(
  metrics: { scrollHeight: number; scrollTop: number; clientHeight: number },
  threshold: number = NEAR_BOTTOM_PX
): boolean {
  return metrics.scrollHeight - metrics.scrollTop - metrics.clientHeight < threshold;
}
