import assert from "node:assert/strict";
import { test } from "node:test";

import { parseContentDispositionFilename } from "../src/lib/content-disposition.ts";

test("reads a quoted plain filename", () => {
  assert.equal(
    parseContentDispositionFilename('attachment; filename="Tai lieu ban ghi - Hop - 2026-12-07.docx"'),
    "Tai lieu ban ghi - Hop - 2026-12-07.docx"
  );
});

test("prefers the UTF-8 filename* parameter", () => {
  assert.equal(
    parseContentDispositionFilename(
      `attachment; filename="artifact.docx"; filename*=UTF-8''Bi%C3%AAn%20b%E1%BA%A3n.docx`
    ),
    "Biên bản.docx"
  );
});

test("falls back to the plain name when filename* is malformed", () => {
  assert.equal(
    parseContentDispositionFilename(`attachment; filename="a.txt"; filename*=UTF-8''%E0%A4%A`),
    "a.txt"
  );
});

test("returns null without a header or a filename", () => {
  assert.equal(parseContentDispositionFilename(null), null);
  assert.equal(parseContentDispositionFilename("attachment"), null);
});
