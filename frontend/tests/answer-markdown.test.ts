import assert from "node:assert/strict";
import { test } from "node:test";
import { parseInline, parseMarkdownBlocks } from "../src/lib/answer-markdown.ts";

test("bold, italic and code markers become emphasis pieces", () => {
  assert.deepEqual(parseInline("bấm **Duyệt** hoặc *Sửa* rồi `ok`"), [
    { kind: "text", text: "bấm " },
    { kind: "bold", text: "Duyệt" },
    { kind: "text", text: " hoặc " },
    { kind: "italic", text: "Sửa" },
    { kind: "text", text: " rồi " },
    { kind: "code", text: "ok" },
  ]);
});

test("an unclosed marker stays as plain text while streaming", () => {
  assert.deepEqual(parseInline("đang viết **dở"), [{ kind: "text", text: "đang viết **dở" }]);
  assert.deepEqual(parseInline("2 * 3 * 4"), [{ kind: "text", text: "2 * 3 * 4" }]);
});

test("lists, headings and paragraphs are separated", () => {
  const blocks = parseMarkdownBlocks("## Kết quả\nĐã soát xong.\n\n- một\n- hai\n1. a\n2. b\nHết");
  assert.deepEqual(blocks, [
    { kind: "heading", level: 2, text: "Kết quả" },
    { kind: "paragraph", text: "Đã soát xong." },
    { kind: "list", ordered: false, items: ["một", "hai"] },
    { kind: "list", ordered: true, items: ["a", "b"] },
    { kind: "paragraph", text: "Hết" },
  ]);
});

test("plain lines keep their line breaks in one paragraph", () => {
  assert.deepEqual(parseMarkdownBlocks("dòng 1\ndòng 2"), [{ kind: "paragraph", text: "dòng 1\ndòng 2" }]);
});
