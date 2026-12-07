/** Most segments the assistant accepts as context in one question (matches the backend limit). */
export const MAX_SELECTED_SEGMENTS = 50;

export type SelectionState = "none" | "some" | "all";

/**
 * Add or remove a group of segments from the selection.
 *
 * When every id is already selected they are all removed; otherwise the missing ones are appended
 * in the given order until the limit is reached.
 *
 * @param selected - Current selection, oldest first.
 * @param ids - Segments the user toggled (one row, or every fragment of a merged turn).
 * @param limit - Largest selection allowed.
 * @returns The new selection.
 */
export function toggleSegments(selected: readonly string[], ids: readonly string[], limit = MAX_SELECTED_SEGMENTS): string[] {
  const current = new Set(selected);
  if (ids.length > 0 && ids.every((id) => current.has(id))) {
    const removed = new Set(ids);
    return selected.filter((id) => !removed.has(id));
  }
  return [...selected, ...ids.filter((id) => !current.has(id))].slice(0, limit);
}

/**
 * Select every segment in ``ids`` without dropping what is already selected elsewhere.
 *
 * @param selected - Current selection.
 * @param ids - Segments to add, in transcript order.
 * @param limit - Largest selection allowed.
 * @returns The new selection, capped at ``limit``.
 */
export function selectSegments(selected: readonly string[], ids: readonly string[], limit = MAX_SELECTED_SEGMENTS): string[] {
  const current = new Set(selected);
  return [...selected, ...ids.filter((id) => !current.has(id))].slice(0, limit);
}

/**
 * How much of ``ids`` is selected, for a tri-state "select all" checkbox.
 *
 * The limit is honoured: when more segments exist than can be selected, selecting the first
 * ``limit`` of them counts as "all" so the checkbox does not look half-done forever.
 *
 * @param selected - Current selection.
 * @param ids - The segments the checkbox controls.
 * @param limit - Largest selection allowed.
 * @returns ``none``, ``some`` or ``all``.
 */
export function selectionState(selected: ReadonlySet<string>, ids: readonly string[], limit = MAX_SELECTED_SEGMENTS): SelectionState {
  const reachable = ids.slice(0, limit);
  const count = reachable.filter((id) => selected.has(id)).length;
  if (count === 0) return "none";
  return count === reachable.length ? "all" : "some";
}

/**
 * Drop selected ids that no longer exist (deleted or replaced segments).
 *
 * @param selected - Current selection.
 * @param existing - Ids of the segments that exist now.
 * @returns The selection restricted to existing segments; the same array when nothing changed.
 */
export function pruneSelection(selected: readonly string[], existing: ReadonlySet<string>): readonly string[] {
  return selected.every((id) => existing.has(id)) ? selected : selected.filter((id) => existing.has(id));
}
