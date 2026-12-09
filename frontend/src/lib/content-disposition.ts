/**
 * Read the file name from a Content-Disposition header.
 *
 * Prefers the RFC 5987 `filename*` form (UTF-8 percent-encoded) and falls back to
 * the plain `filename` parameter.
 *
 * @param header - Raw header value, or null when the response had none.
 * @returns The decoded file name, or null when the header carries none.
 */
export function parseContentDispositionFilename(header: string | null): string | null {
  if (!header) {
    return null;
  }

  const encoded = header.match(/filename\*\s*=\s*(?:UTF-8|utf-8)'[^']*'([^;]+)/);
  if (encoded?.[1]) {
    try {
      return decodeURIComponent(encoded[1].trim());
    } catch {
      // Malformed escape sequence: fall through to the plain parameter.
    }
  }

  const plain = header.match(/filename\s*=\s*(?:"([^"]+)"|([^;]+))/);
  const value = plain?.[1] ?? plain?.[2];
  return value ? value.trim() : null;
}
