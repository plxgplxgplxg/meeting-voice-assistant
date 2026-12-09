/** Inline piece of a line: plain text or emphasis written with markdown markers. */
export type InlineToken = { kind: "text" | "bold" | "italic" | "code"; text: string };

/** Block of an assistant text answer after markdown is read. */
export type MarkdownBlock =
  | { kind: "paragraph"; text: string }
  | { kind: "heading"; level: 1 | 2 | 3; text: string }
  | { kind: "list"; ordered: boolean; items: string[] };

const INLINE = /(\*\*[^*\n]+?\*\*|__[^_\n]+?__|`[^`\n]+`|\*[^\s*][^*\n]*?[^\s*]\*|\*[^\s*]\*)/g;
const HEADING = /^(#{1,3})\s+(.+?)\s*#*\s*$/;
const BULLET = /^\s*[-*+]\s+(.*)$/;
const NUMBERED = /^\s*\d+[.)]\s+(.*)$/;

/**
 * Split one line of an answer into plain, bold, italic and code pieces.
 *
 * Markers that are not closed (for example while the answer is still streaming) stay as text, so
 * the reader never sees a half-rendered state flip into a different one.
 *
 * @param text - A line or paragraph of the answer.
 * @returns Pieces in order; empty pieces are dropped.
 */
export function parseInline(text: string): InlineToken[] {
  const tokens: InlineToken[] = [];
  let last = 0;
  for (const match of Array.from(text.matchAll(INLINE))) {
    const raw = match[0];
    const index = match.index ?? 0;
    if (index > last) tokens.push({ kind: "text", text: text.slice(last, index) });
    if (raw.startsWith("**") || raw.startsWith("__")) tokens.push({ kind: "bold", text: raw.slice(2, -2) });
    else if (raw.startsWith("`")) tokens.push({ kind: "code", text: raw.slice(1, -1) });
    else tokens.push({ kind: "italic", text: raw.slice(1, -1) });
    last = index + raw.length;
  }
  if (last < text.length) tokens.push({ kind: "text", text: text.slice(last) });
  return tokens;
}

/**
 * Read a text block of an answer as headings, bullet or numbered lists and paragraphs.
 *
 * @param text - Answer text without tables (see ``parseAnswerBlocks``).
 * @returns Blocks in order. Consecutive lines of one list form one block; consecutive plain
 *   lines form one paragraph that keeps its line breaks.
 */
export function parseMarkdownBlocks(text: string): MarkdownBlock[] {
  const blocks: MarkdownBlock[] = [];
  let paragraph: string[] = [];
  const flushParagraph = (): void => {
    if (paragraph.length > 0) blocks.push({ kind: "paragraph", text: paragraph.join("\n") });
    paragraph = [];
  };
  const pushItem = (ordered: boolean, item: string): void => {
    const last = blocks[blocks.length - 1];
    if (last?.kind === "list" && last.ordered === ordered) last.items.push(item);
    else blocks.push({ kind: "list", ordered, items: [item] });
  };

  for (const line of text.split("\n")) {
    const heading = HEADING.exec(line);
    const bullet = BULLET.exec(line);
    const numbered = NUMBERED.exec(line);
    if (heading) {
      flushParagraph();
      blocks.push({ kind: "heading", level: heading[1].length as 1 | 2 | 3, text: heading[2] });
    } else if (bullet) {
      flushParagraph();
      pushItem(false, bullet[1]);
    } else if (numbered) {
      flushParagraph();
      pushItem(true, numbered[1]);
    } else if (line.trim() === "") {
      flushParagraph();
    } else {
      paragraph.push(line);
    }
  }
  flushParagraph();
  return blocks;
}
