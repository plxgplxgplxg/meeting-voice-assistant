export type ResizeOrientation = "vertical" | "horizontal";

export interface SizeLimits {
  min: number;
  max: number;
}

export interface KeyResizeInput {
  key: string;
  shiftKey?: boolean;
  size: number;
  limits: SizeLimits;
  step: number;
  orientation: ResizeOrientation;
  /** True when moving the pointer right/down makes the panel smaller (a panel on the right or bottom). */
  invert: boolean;
}

export type SizeStorage = Pick<Storage, "getItem" | "setItem">;

const SHIFT_STEP_FACTOR = 4;

/**
 * Restricts a size to its limits and rounds it to whole pixels.
 *
 * When the limits cross (a container too small for both panels) the minimum wins, so a panel is
 * never smaller than its readable minimum.
 *
 * @param value - Requested size in px.
 * @param limits - Inclusive minimum and maximum in px.
 * @returns The clamped, rounded size.
 */
export function clampSize(value: number, { min, max }: SizeLimits): number {
  if (!Number.isFinite(value)) return min;
  return Math.max(min, Math.min(Math.max(min, max), Math.round(value)));
}

/**
 * Largest size a panel may take while its sibling keeps its minimum.
 *
 * @param containerSize - Size of the container along the resized axis, in px.
 * @param reserved - Space that must stay free for the sibling and the handle, in px.
 * @param hardMax - Absolute cap in px.
 * @returns The dynamic maximum, never above ``hardMax``.
 */
export function computeMaxSize(containerSize: number, reserved: number, hardMax: number): number {
  if (!Number.isFinite(containerSize) || containerSize <= 0) return hardMax;
  return Math.min(hardMax, Math.floor(containerSize - reserved));
}

/**
 * Height a workspace may use so that it ends at the bottom of the viewport.
 *
 * @param viewportHeight - Height of the viewport in px.
 * @param top - Distance from the top of the document to the workspace, in px.
 * @param bottomMargin - Space to keep below the workspace, in px.
 * @param minHeight - Smallest height worth giving the workspace, in px.
 * @returns The height in px, at least ``minHeight``.
 */
export function computeFillHeight(
  viewportHeight: number,
  top: number,
  bottomMargin: number,
  minHeight: number
): number {
  return Math.max(minHeight, Math.floor(viewportHeight - top - bottomMargin));
}

/**
 * Reads a stored size, ignoring anything missing, malformed or unavailable.
 *
 * @param storage - A storage object, or ``null`` when none is available (server render).
 * @param key - Storage key.
 * @param limits - Limits the stored value is clamped to.
 * @returns The stored size, or ``null`` when there is nothing usable.
 */
export function readStoredSize(
  storage: SizeStorage | null,
  key: string,
  limits: SizeLimits
): number | null {
  if (!storage) return null;
  let raw: string | null;
  try {
    raw = storage.getItem(key);
  } catch {
    return null;
  }
  if (raw === null || raw.trim() === "") return null;
  const parsed = Number(raw);
  return Number.isFinite(parsed) && parsed > 0 ? clampSize(parsed, limits) : null;
}

/**
 * Stores a size; a full or blocked storage is not an error for the user.
 *
 * @param storage - A storage object, or ``null`` when none is available.
 * @param key - Storage key.
 * @param value - Size in px.
 */
export function writeStoredSize(storage: SizeStorage | null, key: string, value: number): void {
  if (!storage) return;
  try {
    storage.setItem(key, String(value));
  } catch {
    // Private mode or quota: the size still applies for this visit.
  }
}

/**
 * Size after an arrow, Home or End key on a resize handle.
 *
 * Arrows move the boundary in their own direction, so for a panel on the right ArrowLeft makes it
 * wider. Shift moves four times as far. Home goes to the minimum and End to the maximum.
 *
 * @param input - Key pressed, current size, limits, step and how the handle is laid out.
 * @returns The new size, or ``null`` when the key does not resize.
 */
export function nextSizeFromKey({
  key,
  shiftKey = false,
  size,
  limits,
  step,
  orientation,
  invert,
}: KeyResizeInput): number | null {
  if (key === "Home") return limits.min;
  if (key === "End") return Math.max(limits.min, limits.max);

  const forward = orientation === "vertical" ? "ArrowRight" : "ArrowDown";
  const backward = orientation === "vertical" ? "ArrowLeft" : "ArrowUp";
  if (key !== forward && key !== backward) return null;

  const distance = step * (shiftKey ? SHIFT_STEP_FACTOR : 1);
  const towardEnd = key === forward;
  const growth = towardEnd === invert ? -distance : distance;
  return clampSize(size + growth, limits);
}
