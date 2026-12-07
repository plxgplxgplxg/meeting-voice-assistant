export const LOGIN_PATH = "/login";

/** Page opened after signing in when no destination was requested. */
export const HOME_PATH = "/meetings";

const MEETING_PATH = /^\/meetings\/[^/]+\/?$/;

/**
 * Accept a post-login destination only when it stays on this site.
 *
 * Rejects absolute URLs and protocol-relative paths so a crafted `next` parameter
 * cannot turn the login page into an open redirect.
 *
 * @param next - Raw value of the `next` query parameter.
 * @returns The path to open after signing in, `HOME_PATH` when the value is missing or unsafe.
 */
export function safeNextPath(next: string | null | undefined): string {
  if (!next || next === "/" || !next.startsWith("/")) return HOME_PATH;
  if (next.startsWith("//") || next.startsWith("/\\")) return HOME_PATH;
  return next;
}

/**
 * Build the login URL that returns the user to the page they were denied.
 *
 * @param nextPath - Path and query of the protected page.
 * @returns Login path carrying the destination in `next`.
 */
export function buildLoginUrl(nextPath: string): string {
  return `${LOGIN_PATH}?next=${encodeURIComponent(nextPath)}`;
}

/**
 * Tell whether a page may be opened without signing in.
 *
 * Only a meeting page carrying a share token qualifies; the backend decides whether
 * the token is valid and shows an error otherwise.
 *
 * @param pathname - Current path.
 * @param search - Current query string, with or without the leading question mark.
 * @returns True for a meeting opened through a share link.
 */
export function allowsGuestAccess(pathname: string, search: string): boolean {
  if (!MEETING_PATH.test(pathname)) return false;
  return Boolean(new URLSearchParams(search).get("share"));
}
