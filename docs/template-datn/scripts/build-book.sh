#!/usr/bin/env bash
# Concatenate the thesis files in reading order into build/do-an-tot-nghiep.md
# (and build/do-an-tot-nghiep.docx when Pandoc is installed).
# Usage: bash docs/template-datn/scripts/build-book.sh
set -euo pipefail

BOOK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$BOOK_DIR/build"
OUT_MD="$OUT_DIR/do-an-tot-nghiep.md"
mkdir -p "$OUT_DIR"
: > "$OUT_MD"

for file in "$BOOK_DIR"/[0-9]*.md; do
  # Drop the previous/next navigation footer of each page, keep a page break marker.
  sed '/^\[Trang trước:/d; /^\[Trang sau:/d; /^\[Về đầu quyển\]/d' "$file" \
    | sed 's#](diagrams/#](../diagrams/#g; s#](images/#](../images/#g' >> "$OUT_MD"
  printf '\n\n<div style="page-break-after: always;"></div>\n\n' >> "$OUT_MD"
done
echo "Wrote $OUT_MD"

if command -v pandoc >/dev/null 2>&1; then
  (cd "$OUT_DIR" && pandoc do-an-tot-nghiep.md -o do-an-tot-nghiep.docx --resource-path=. )
  echo "Wrote $OUT_DIR/do-an-tot-nghiep.docx"
else
  echo "Pandoc not found: skipped DOCX export."
fi
