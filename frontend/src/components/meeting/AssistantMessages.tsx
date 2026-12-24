import React from "react";
import { Bot, Check, Clock, User } from "lucide-react";
import { Spinner } from "@/components/ui/Spinner";
import { parseAnswerBlocks } from "@/lib/answer-blocks";
import { parseInline, parseMarkdownBlocks } from "@/lib/answer-markdown";
import { displaySpeaker } from "@/lib/speaker-label";
import { cn, formatDuration } from "@/lib/utils";
import type { LiveTurn } from "@/lib/assistant-events";
import Link from "next/link";
import { AssistantCards } from "@/components/assistant/AssistantCards";
import { cardHref } from "@/lib/deep-links";
import type { AssistantCard, Citation } from "@/types/api";

type Role = "user" | "assistant";

/** Sources under an answer, shown only when the text itself does not link to them. */
export function CitationChips({
  text,
  citations,
  onCitation,
}: {
  text: string;
  citations: Citation[];
  onCitation: (citation: Citation) => void;
}) {
  if (citations.length === 0 || /\[S\d+\]/.test(text)) return null;
  return (
    <div className="mt-3 flex flex-wrap gap-1.5 border-t border-black/5 pt-2.5">
      {citations.map((citation, index) => (
        <button
          key={index}
          type="button"
          onClick={() => onCitation(citation)}
          title="Xem đoạn phiên âm được trích dẫn"
          className="flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-ink-soft shadow-hairline transition-shadow hover:shadow-hairline-hover"
        >
          <Clock aria-hidden="true" className="h-3 w-3" />
          <span>
            {citation.meeting_title ? `${citation.meeting_title} • ` : ""}
            {citation.speaker_label ? `${displaySpeaker(citation.speaker_label)} • ` : ""}
            {formatDuration(citation.start_time)}
          </span>
        </button>
      ))}
    </div>
  );
}

/** Render verified citation labels as buttons while leaving unknown labels as plain text. */
export function CitationText({
  text,
  citations,
  onCitation,
  cards = [],
}: {
  text: string;
  citations: Citation[];
  onCitation: (citation: Citation) => void;
  cards?: AssistantCard[];
}) {
  const cardByLabel = new Map(cards.map((card) => [card.label, card]));
  const labels = Array.from(new Set(text.match(/\[S\d+\]/g) ?? []));
  const lookup = new Map<string, Citation>();
  const normalize = (label: string): string => String(Number(label.replace(/\D/g, "")));
  citations.forEach((citation, index) => {
    const label = citation.label ?? (labels.length === citations.length ? labels[index] : undefined);
    if (label) lookup.set(normalize(label), citation);
  });
  const renderCitations = (value: string, keyPrefix: string): React.ReactNode =>
    value.split(/(\[[STM]\d+\])/g).map((part, index) => {
      const card = /^\[[MT]\d+\]$/.test(part) ? cardByLabel.get(part.slice(1, -1)) : undefined;
      if (card) {
        return (
          <Link
            key={`${keyPrefix}-${index}-${part}`}
            href={cardHref(card)}
            aria-label={`Mở ${card.type === "meeting" ? card.title : card.meeting_title}`}
            className="mx-0.5 rounded bg-brand-light px-1 text-[0.85em] font-medium text-brand hover:bg-brand-hover"
          >
            Mở
          </Link>
        );
      }
      if (/^\[[MT]\d+\]$/.test(part)) return "";
      const source = /^\[S\d+\]$/.test(part) ? lookup.get(normalize(part)) : undefined;
      return source ? (
        <button
          key={`${keyPrefix}-${index}-${part}`}
          type="button"
          onClick={() => onCitation(source)}
          aria-label={`Xem đoạn lúc ${formatDuration(source.start_time)}`}
          title={[source.meeting_title, source.speaker_label && displaySpeaker(source.speaker_label)].filter(Boolean).join(", ")}
          className="mx-0.5 rounded bg-brand-light px-1 text-[0.85em] font-medium tabular-nums text-brand hover:bg-brand-hover"
        >
          {formatDuration(source.start_time)}
        </button>
      ) : (
        part
      );
    });
  const renderInline = (value: string, keyPrefix: string): React.ReactNode =>
    parseInline(value).map((token, index) => {
      const key = `${keyPrefix}-i${index}`;
      const content = renderCitations(token.text, key);
      if (token.kind === "bold") return <strong key={key} className="font-semibold text-ink">{content}</strong>;
      if (token.kind === "italic") return <em key={key}>{content}</em>;
      if (token.kind === "code") {
        return <code key={key} className="rounded bg-white px-1 py-0.5 font-mono text-[0.85em] text-ink">{token.text}</code>;
      }
      return <React.Fragment key={key}>{content}</React.Fragment>;
    });
  const renderText = (text: string, blockIndex: number): React.ReactNode =>
    parseMarkdownBlocks(text).map((block, index) => {
      const key = `${blockIndex}-${index}`;
      if (block.kind === "heading") {
        return (
          <p key={key} className="font-semibold text-ink">
            {renderInline(block.text, key)}
          </p>
        );
      }
      if (block.kind === "list") {
        const List = block.ordered ? "ol" : "ul";
        return (
          <List key={key} className={cn("space-y-1 pl-5", block.ordered ? "list-decimal" : "list-disc")}>
            {block.items.map((item, itemIndex) => (
              <li key={itemIndex}>{renderInline(item, `${key}-${itemIndex}`)}</li>
            ))}
          </List>
        );
      }
      return (
        <p key={key} className="whitespace-pre-wrap">
          {renderInline(block.text, key)}
        </p>
      );
    });

  return (
    <div className="space-y-2">
      {parseAnswerBlocks(text).map((block, blockIndex) =>
        block.kind === "text" ? (
          <div key={blockIndex} className="space-y-2">
            {renderText(block.text, blockIndex)}
          </div>
        ) : (
          <div key={blockIndex} className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-[13px]">
              <thead>
                <tr>
                  {block.header.map((cell, column) => (
                    <th key={column} className="border-b border-line-strong px-2 py-1.5 font-medium text-ink">
                      {renderInline(cell, `${blockIndex}-h${column}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {block.rows.map((row, rowIndex) => (
                  <tr key={rowIndex} className="border-b border-line last:border-0">
                    {row.map((cell, column) => (
                      <td key={column} className="px-2 py-1.5 align-top">
                        {renderInline(cell, `${blockIndex}-${rowIndex}-${column}`)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}
    </div>
  );
}

export function UngroundedNotice({ grounded }: { grounded: boolean | null | undefined }) {
  if (grounded !== false) return null;
  return <p className="mt-2 text-xs font-medium text-warning-ink">Câu trả lời không có trích dẫn</p>;
}

export function Avatar({ role }: { role: Role }) {
  const Icon = role === "assistant" ? Bot : User;
  return (
    <span
      aria-hidden="true"
      className={cn(
        "mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full",
        role === "assistant" ? "bg-ink text-white" : "bg-surface-hover text-ink-soft"
      )}
    >
      <Icon className="h-3.5 w-3.5" />
    </span>
  );
}

interface BubbleProps {
  role: Role;
  isError?: boolean;
  children: React.ReactNode;
}

/** Rounded message container: dark for the user, soft gray for the assistant, red for errors. */
export function Bubble({ role, isError = false, children }: BubbleProps) {
  return (
    <div
      className={cn(
        "max-w-[85%] rounded-2xl p-3 text-sm leading-relaxed",
        role === "user"
          ? "bg-ink text-white"
          : isError
          ? "bg-danger-soft text-danger-ink"
          : "bg-surface text-ink-soft"
      )}
    >
      {children}
    </div>
  );
}

interface LiveTurnViewProps {
  turn: LiveTurn;
  onCitation: (citation: Citation) => void;
  onDismissError: () => void;
  onRetry?: () => void;
}

/** The question being answered right now: tool activity, streamed text, citations or error. */
export function LiveTurnView({ turn, onCitation, onDismissError, onRetry }: LiveTurnViewProps) {
  const isWaiting = !turn.text && !turn.error && turn.tools.length === 0;
  return (
    <>
      <div className="flex justify-end gap-2.5">
        <Bubble role="user">{turn.question}</Bubble>
        <Avatar role="user" />
      </div>
      <div className="flex gap-2.5">
        <Avatar role="assistant" />
        <div className="max-w-[85%] space-y-2">
          {turn.tools.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {turn.tools.map((tool, index) => (
                <span
                  key={`${tool.name}-${index}`}
                  className="flex items-center gap-1.5 rounded-full bg-surface px-2.5 py-0.5 text-xs font-medium text-ink-soft"
                >
                  {tool.done ? (
                    <Check aria-hidden="true" className="h-3 w-3 text-success" />
                  ) : (
                    <Spinner className="h-3 w-3" />
                  )}
                  <span>{tool.label}</span>
                </span>
              ))}
            </div>
          )}
          {(turn.text || turn.error) && (
            <div
              className={cn(
                "rounded-2xl p-3 text-sm leading-relaxed",
                turn.error ? "bg-danger-soft text-danger-ink" : "bg-surface text-ink-soft"
              )}
            >
              <CitationText
                text={turn.error ?? turn.text}
                citations={turn.citations}
                onCitation={onCitation}
                cards={turn.cards}
              />
              {!turn.error && <AssistantCards cards={turn.cards} />}
              {!turn.error && <CitationChips text={turn.text} citations={turn.citations} onCitation={onCitation} />}
              {!turn.error && <UngroundedNotice grounded={turn.grounded} />}
              {turn.error && (
                <div className="mt-2 flex items-center gap-3">
                  {onRetry && (
                    <button
                      type="button"
                      data-testid="retry-assistant-turn"
                      onClick={onRetry}
                      className="min-h-6 text-xs font-medium underline underline-offset-2"
                    >
                      Thử lại
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={onDismissError}
                    className="min-h-6 text-xs font-medium underline underline-offset-2"
                  >
                    Đóng
                  </button>
                </div>
              )}
            </div>
          )}
          {isWaiting && <Spinner className="text-ink-muted" />}
        </div>
      </div>
    </>
  );
}
