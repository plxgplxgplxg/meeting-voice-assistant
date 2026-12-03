export interface ProposedOperation {
  op: string;
  segment_id?: string;
  segment_ids?: string[];
}

/**
 * Positions of the operations that touch only the given segments, for approving one page of a
 * large proposal.
 *
 * Partial approval is only safe when every operation targets exactly one segment (an edit of one
 * segment, a one-segment redaction, and so on); an operation spanning several segments could
 * straddle pages, so no partial selection is offered then.
 *
 * @param operations - The operations stored in the proposal payload, in order.
 * @param segmentIds - Segment ids shown on the page.
 * @returns Indexes into ``operations``, or null when the proposal cannot be approved page by page.
 */
export function operationIndexesForSegments(
  operations: ProposedOperation[],
  segmentIds: string[]
): number[] | null {
  const wanted = new Set(segmentIds);
  const indexes: number[] = [];
  for (let index = 0; index < operations.length; index += 1) {
    const operation = operations[index];
    const targets = operation.segment_ids ?? (operation.segment_id ? [operation.segment_id] : []);
    if (targets.length !== 1) return null;
    if (wanted.has(targets[0])) indexes.push(index);
  }
  return indexes;
}

/**
 * Number of pages of a proposal preview.
 *
 * @param total - Segments changed.
 * @param pageSize - Segments per page.
 * @returns At least one page.
 */
export function pageCount(total: number, pageSize: number): number {
  return Math.max(1, Math.ceil(total / Math.max(1, pageSize)));
}
