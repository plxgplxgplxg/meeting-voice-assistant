/** A piece of an assistant answer: plain text (kept as written) or a GFM table. */
export type AnswerBlock =
  | { kind: "text"; text: string }
  | { kind: "table"; header: string[]; rows: string[][] };

const SEPARATOR_ROW = /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/;

function splitRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isTableLine(line: string): boolean {
  return line.trim().startsWith("|") && line.includes("|", line.indexOf("|") + 1);
}

/**
 * Split an assistant answer into text and table blocks.
 *
 * The model writes tables as GitHub-style pipe tables; shown raw they are unreadable. Only a
 * header row followed by a separator row starts a table, so a stray "|" in prose stays text.
 *
 * @param answer - Answer text as streamed or stored.
 * @returns Blocks in order; adjacent text lines are merged into one text block.
 */
export function parseAnswerBlocks(answer: string): AnswerBlock[] {
  const lines = answer.split("\n");
  const blocks: AnswerBlock[] = [];
  let pending: string[] = [];
  const flush = (): void => {
    if (pending.length > 0) blocks.push({ kind: "text", text: pending.join("\n") });
    pending = [];
  };

  for (let index = 0; index < lines.length; index += 1) {
    const isTableStart = isTableLine(lines[index]) && index + 1 < lines.length && SEPARATOR_ROW.test(lines[index + 1]);
    if (!isTableStart) {
      pending.push(lines[index]);
      continue;
    }
    flush();
    const header = splitRow(lines[index]);
    const rows: string[][] = [];
    index += 2;
    while (index < lines.length && isTableLine(lines[index])) {
      const cells = splitRow(lines[index]);
      rows.push(header.map((_, column) => cells[column] ?? ""));
      index += 1;
    }
    index -= 1;
    blocks.push({ kind: "table", header, rows });
  }
  flush();
  return blocks;
}
