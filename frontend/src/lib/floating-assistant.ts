const MEETING_PAGE = /^\/meetings\/[^/]+/;

/**
 * Whether the floating assistant is shown on a page.
 *
 * A recording's own page has an assistant tab that already defaults to that recording, so the
 * floating one steps aside there.
 *
 * @param pathname - Current route path.
 * @returns False on the page of one recording, true elsewhere.
 */
export function showsFloatingAssistant(pathname: string): boolean {
  return !MEETING_PAGE.test(pathname);
}
