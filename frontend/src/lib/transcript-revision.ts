export const REVISION_CONFLICT_CODE = "TRANSCRIPT_REVISION_CONFLICT";
export const REVISION_CONFLICT_MESSAGE =
  "Transcript đã được thay đổi ở nơi khác, đã tải lại";

interface ErrorLike {
  status?: unknown;
  code?: unknown;
}

/**
 * Tell whether a failed request lost an optimistic-concurrency race.
 *
 * @param error - Any caught value.
 * @returns True for a 409 carrying the transcript revision conflict code.
 */
export function isRevisionConflict(error: unknown): boolean {
  if (typeof error !== "object" || error === null) return false;
  const { status, code } = error as ErrorLike;
  return status === 409 && code === REVISION_CONFLICT_CODE;
}

/**
 * Replace the backend wording of a revision conflict with the message shown to users.
 *
 * @param error - Any caught value.
 * @returns The same value, or a copy with the user-facing message for a conflict.
 */
export function explainConflict(error: unknown): unknown {
  if (!isRevisionConflict(error)) return error;
  return { ...(error as object), message: REVISION_CONFLICT_MESSAGE };
}

/**
 * Raise the cached transcript revision of a meeting after a successful edit.
 *
 * The revision never moves backwards, so a late response cannot undo a newer one.
 *
 * @param meeting - Cached meeting, if loaded.
 * @param revision - Revision reported by the server after the edit.
 * @returns The meeting with the newer revision, or the same object when nothing changes.
 */
export function withRevision<T extends { transcript_revision: number }>(
  meeting: T | undefined,
  revision: number
): T | undefined {
  if (!meeting || meeting.transcript_revision >= revision) return meeting;
  return { ...meeting, transcript_revision: revision };
}
