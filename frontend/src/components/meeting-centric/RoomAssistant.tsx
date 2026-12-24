"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Send, X } from "lucide-react";
import { PanelFrame } from "./RoomPanels";
import { CitationText } from "@/components/meeting/AssistantMessages";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { listAgentActions, streamConversationTurn } from "@/lib/api/assistant";
import { mutateJson } from "@/lib/api/meeting-centric";
import { emptyTurn, reduceTurn, type LiveTurn } from "@/lib/assistant-events";
import { MeetingProposalCard } from "./MeetingProposalCard";
import { useI18n } from "@/lib/i18n/I18nProvider";
import type { StreamSegment } from "@/lib/meeting-events";
import { formatDuration } from "@/lib/utils";
import type { AgentAction } from "@/types/api";
import { filterRecipes, type AssistantRecipe } from "@/lib/assistant-recipes";

interface CardExcerpt { text: string; segment_order: number }
interface Card {
  id: string;
  kind: string;
  payload: {
    text?: string; first?: CardExcerpt; commitments?: CardExcerpt[]; questions?: CardExcerpt[];
    source_meeting_id?: string; segment_order?: number;
  };
}

interface RoomAssistantProps {
  meetingId: string;
  canShare: boolean;
  /** Whether the host allows the assistant in this room. */
  enabled: boolean;
  /** Draft lines on screen, used to show the time of a source line. */
  lines: readonly StreamSegment[];
  jump: (line: number) => void;
  /** Turns the assistant on or off for everyone; omitted for viewers who are not the host. */
  onToggle?: (enabled: boolean) => void;
}

/**
 * Private room conversation with quick questions and the cards the assistant raises by itself.
 *
 * @param props - The meeting, the viewer's rights, the visible lines and the jump action.
 * @returns The assistant panel.
 */
export function RoomAssistant({ meetingId, canShare, enabled, lines, jump, onToggle }: RoomAssistantProps) {
  const { t, locale } = useI18n();
  const queries = useQueryClient();
  const [question, setQuestion] = useState("");
  const [messageId, setMessageId] = useState<string>();
  const [turn, setTurn] = useState<LiveTurn>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const conversation = useRef<string>(null);
  const answerRef = useRef<HTMLElement>(null);
  const running = useRef<AbortController>(null);
  const key = ["meeting-room", meetingId, "cards"];
  const base = `/meetings/${meetingId}/room`;
  const recipes = useQuery({ queryKey: ["recipes", "live"], queryFn: () => fetchApi<AssistantRecipe[]>("/agent/recipes?scope=live") });
  const cards = useQuery({ queryKey: key, queryFn: () => fetchApi<Card[]>(base + "/cards"), enabled });
  const proposals = useQuery({
    queryKey: ["room-qa-proposals", meetingId],
    queryFn: () => listAgentActions(meetingId, "proposed"),
    enabled: canShare,
  });
  const [cardProposal, setCardProposal] = useState<AgentAction>();
  const createTasks = useMutation({
    mutationFn: (cardId: string) => mutateJson<AgentAction>(`${base}/cards/${cardId}:propose-tasks`, "POST"),
    onSuccess: (proposal) => setCardProposal(proposal),
  });
  const mutate = useMutation({
    mutationFn: ({ suffix, body }: { suffix: string; body: object }) => mutateJson(base + suffix, "POST", body),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["meeting-room", meetingId] }),
  });
  useEffect(() => () => running.current?.abort(), []);
  const asked = turn?.question;
  useEffect(() => {
    if (asked) answerRef.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [asked, busy]);

  async function ask(message: string, recipeId?: string): Promise<void> {
    if (!message.trim() || running.current) return;
    const controller = new AbortController();
    running.current = controller;
    setBusy(true);
    setError("");
    setTurn(emptyTurn(message));
    setMessageId(undefined);
    try {
      if (!conversation.current) {
        conversation.current = (await mutateJson<{ id: string }>("/conversations", "POST", {
          scope: "live_meeting", meeting_id: meetingId,
        })).id;
      }
      await streamConversationTurn(conversation.current, message, (event) => {
        if (event.type === "proposal") void queries.invalidateQueries({ queryKey: ["room-qa-proposals", meetingId] });
        if (event.type === "done") setMessageId(event.data.message_id);
        setTurn((previous) => reduceTurn(previous ?? emptyTurn(message), event));
      }, controller.signal, undefined, crypto.randomUUID(), recipeId);
    } catch (cause) {
      if (!controller.signal.aborted) setError(getErrorMessage(cause, t("ask")));
    } finally {
      running.current = null;
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  function submit(event: FormEvent): void {
    event.preventDefault();
    const typed = question.trim();
    if (!typed) return;
    if (typed.startsWith("/")) {
      const selected = filterRecipes(recipes.data ?? [], typed)[0];
      if (selected) { void ask(selected[locale === "vi" ? "label_vi" : "label_en"], selected.id); setQuestion(""); return; }
    }
    void ask(typed);
    setQuestion("");
  }

  const label = (recipe: AssistantRecipe): string => recipe[locale === "vi" ? "label_vi" : "label_en"];
  const timeOf = (order: number): string => {
    const line = lines.find((candidate) => candidate.order === order);
    return line ? formatDuration(line.start) : "";
  };
  const failure = error || turn?.error || (createTasks.error || mutate.error || cards.error || recipes.error
    ? getErrorMessage(createTasks.error || mutate.error || cards.error || recipes.error, t("ask")) : "");
  const toggle = onToggle && <label className="flex items-center gap-2 text-[13px] text-ink-muted">
    <input type="checkbox" className="h-3.5 w-3.5 accent-ink" checked={enabled} onChange={(event) => onToggle(event.target.checked)} />{t("ai_on")}
  </label>;

  if (!enabled) return <div className="space-y-4 p-4">
    <p role="status" className="py-6 text-center text-sm text-ink-muted">{locale === "vi" ? "Chủ trì đã tắt trợ lý trong phòng" : "The host turned the assistant off"}</p>
    {toggle}
  </div>;

  return <PanelFrame footer={<div className="space-y-2.5">
    <div className="flex gap-1.5 overflow-x-auto pb-0.5">{filterRecipes(recipes.data ?? [], question.startsWith("/") ? question : "").map((recipe) =>
      <Button key={recipe.id} size="sm" className="shrink-0 px-3" disabled={busy} onClick={() => void ask(label(recipe), recipe.id)}>{label(recipe)}</Button>)}</div>
    <form className="flex gap-2" onSubmit={submit}>
      <input className="min-w-0 flex-1 rounded-full border border-line bg-white px-4 py-2 text-sm" aria-label={t("ai_compose_ph")}
        placeholder={t("ai_compose_ph")} maxLength={4000} value={question} onChange={(event) => setQuestion(event.target.value)} />
      <Button type="submit" variant="primary" size="icon" loading={busy} disabled={!question.trim()} aria-label={t("send")}>
        {!busy && <Send aria-hidden="true" className="h-4 w-4" />}</Button>
    </form>
    <div className="flex flex-wrap items-center justify-between gap-2 text-[13px] text-ink-muted"><span>{t("ai_private")}</span>{toggle}</div>
  </div>}>
    <div className="space-y-4">
      {!turn && cards.data?.length === 0 && <p className="py-8 text-center text-sm text-ink-muted">
        {locale === "vi" ? "Hỏi về những gì mọi người đã nói" : "Ask about what has been said"}</p>}
      {cards.data?.map((card) => <article key={card.id} className="rounded-xl bg-surface/70 p-3.5">
        <div className="flex items-center justify-between gap-2"><h3 className="text-sm font-medium text-ink">{t(card.kind === "memory" ? "card_memory" : "card_turn")}</h3>
          <Button size="icon-sm" variant="ghost" aria-label={t("dismiss")} title={t("dismiss")} onClick={() => mutate.mutate({ suffix: `/cards/${card.id}:dismiss`, body: {} })}>
            <X aria-hidden="true" className="h-3.5 w-3.5" /></Button></div>
        {card.payload.text && <p className="text-sm">{card.payload.text}</p>}
        {card.payload.source_meeting_id && <Link className="text-sm underline underline-offset-4"
          href={`/meetings/${card.payload.source_meeting_id}${card.payload.segment_order == null ? "" : `?line=${card.payload.segment_order}`}`}>
          {locale === "vi" ? "Mở cuộc họp nguồn" : "Open source meeting"}
        </Link>}
        <ul className="space-y-1">{[card.payload.first, ...(card.payload.commitments ?? []), ...(card.payload.questions ?? [])]
          .filter((excerpt): excerpt is CardExcerpt => !!excerpt)
          .filter((excerpt, index, list) => list.findIndex((item) => item.segment_order === excerpt.segment_order) === index)
          .map((excerpt) => <li key={excerpt.segment_order}>
            <button type="button" className="flex w-full gap-2.5 rounded-md py-1 text-left text-sm text-ink-soft hover:text-ink" onClick={() => jump(excerpt.segment_order)}>
              <span className="w-9 shrink-0 pt-0.5 text-xs tabular-nums text-ink-muted">{timeOf(excerpt.segment_order)}</span>
              <span>{excerpt.text}</span>
            </button>
          </li>)}</ul>
        {canShare && !!card.payload.commitments?.length &&
          <Button size="sm" className="mt-2" loading={createTasks.isPending} onClick={() => createTasks.mutate(card.id)}>{t("make_task")}</Button>}
      </article>)}
      {cardProposal && <MeetingProposalCard key={cardProposal.id} proposal={cardProposal} />}
      {proposals.data?.filter((proposal) => proposal.id !== cardProposal?.id && (proposal.kind === "task_create" || proposal.kind === "agenda_set")).map((proposal) =>
        <MeetingProposalCard key={proposal.id} proposal={proposal} />)}
      {turn && <article ref={answerRef} className="space-y-2.5" aria-live="polite">
        <h3 className="ml-auto w-fit max-w-[85%] rounded-2xl bg-ink px-3.5 py-2 text-sm text-white">{turn.question}</h3>
        {turn.text ? <div className="text-sm leading-relaxed text-ink">
          <CitationText text={turn.text} citations={turn.citations} onCitation={(source) => { if (source.segment_order != null) jump(source.segment_order); }} />
        </div> : busy && <Spinner className="text-ink-muted" />}
        {canShare && messageId && !busy && <Button size="sm" loading={mutate.isPending}
          onClick={() => mutate.mutate({ suffix: "/ai:share", body: { message_id: messageId } })}>{t("share_chat")}</Button>}
      </article>}
      {failure && <Alert>{failure}</Alert>}
    </div>
  </PanelFrame>;
}
