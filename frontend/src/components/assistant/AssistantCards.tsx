import React from "react";
import Link from "next/link";
import { CalendarDays, CheckCircle2, Circle, Clock, FileAudio, FolderKanban } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { cardHref } from "@/lib/deep-links";
import { cn } from "@/lib/utils";
import type { AssistantCard, MeetingCardData, TaskCardData } from "@/types/api";

function formatDay(value: string | null | undefined): string {
  if (!value) return "chưa đặt";
  const [year, month, day] = value.slice(0, 10).split("-");
  return `${day}/${month}/${year}`;
}

const CARD_CLASS =
  "block rounded-xl border border-line bg-white p-3 text-left transition-shadow hover:shadow-hairline-hover focus-visible:outline focus-visible:outline-2";

/** Card of a recording the assistant pointed at; opens that recording. */
export function MeetingCard({ card }: { card: MeetingCardData }) {
  return (
    <Link href={cardHref(card)} className={CARD_CLASS} data-testid="meeting-card">
      <div className="flex items-start gap-2.5">
        <FileAudio aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-ink-muted" />
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-ink">{card.title}</p>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-muted">
            <span className="flex items-center gap-1">
              <CalendarDays aria-hidden="true" className="h-3 w-3" />
              {formatDay(card.meeting_date)}
            </span>
            {card.category_label && <span>{card.category_label}</span>}
            {card.project_names?.map((name) => (
              <span key={name} className="flex items-center gap-1">
                <FolderKanban aria-hidden="true" className="h-3 w-3" />
                {name}
              </span>
            ))}
            {card.is_deleted && <Badge tone="warning">Trong thùng rác{card.deleted_at ? ` · ${formatDay(card.deleted_at)}` : ""}</Badge>}
            {card.processing && <Badge tone="warning">Đang xử lý</Badge>}
          </p>
          {card.summary_snippet && <p className="mt-1.5 line-clamp-2 text-xs text-ink-soft">{card.summary_snippet}</p>}
        </div>
      </div>
    </Link>
  );
}

/** Card of an action item the assistant pointed at; opens its recording with the task highlighted. */
export function TaskCard({ card }: { card: TaskCardData }) {
  const done = card.status === "completed";
  const Icon = done ? CheckCircle2 : Circle;
  return (
    <Link href={cardHref(card)} className={CARD_CLASS} data-testid="task-card">
      <div className="flex items-start gap-2.5">
        <Icon aria-hidden="true" className={cn("mt-0.5 h-4 w-4 shrink-0", done ? "text-success" : "text-ink-muted")} />
        <div className="min-w-0 flex-1">
          <p className={cn("text-sm font-medium text-ink", done && "line-through decoration-ink-faint")}>{card.description}</p>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-muted">
            <span>{card.assignee}</span>
            <span className="flex items-center gap-1">
              <Clock aria-hidden="true" className="h-3 w-3" />
              Hạn {formatDay(card.due_date)}
            </span>
            {card.overdue && <Badge tone="danger">Quá hạn</Badge>}
          </p>
          <p className="mt-1 truncate text-xs text-ink-faint">
            {card.meeting_title} · {formatDay(card.meeting_date)}
          </p>
        </div>
      </div>
    </Link>
  );
}

/**
 * Cards under an assistant answer, one per recording or task the answer cited.
 *
 * @param props - The cards in citation order.
 * @returns The list, or nothing when there are none.
 */
export function AssistantCards({ cards }: { cards: AssistantCard[] }) {
  if (cards.length === 0) return null;
  return (
    <div className="mt-3 grid gap-2 border-t border-black/5 pt-3" data-testid="assistant-cards">
      {cards.map((card) =>
        card.type === "meeting" ? <MeetingCard key={card.label} card={card} /> : <TaskCard key={card.label} card={card} />
      )}
    </div>
  );
}
