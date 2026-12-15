"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { fetchApi, getErrorMessage } from "@/lib/api";
import { listAgentActions, streamConversationTurn } from "@/lib/api/assistant";
import { mutateJson } from "@/lib/api/meeting-centric";
import { emptyTurn, reduceTurn, type LiveTurn } from "@/lib/assistant-events";
import { MeetingProposalCard } from "./MeetingProposalCard";
import { useI18n } from "@/lib/i18n/I18nProvider";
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

/** Run private room conversations and display proactive cards. */
export function RoomAssistant({ meetingId, canShare, jump }: { meetingId: string; canShare: boolean; jump: (line: number) => void }) {
  const { t, locale } = useI18n();
  const queries = useQueryClient();
  const [question, setQuestion] = useState("");
  const [messageId, setMessageId] = useState<string>();
  const [turn, setTurn] = useState<LiveTurn>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const conversation = useRef<string>(null);
  const running = useRef<AbortController>(null);
  const key = ["meeting-room", meetingId, "cards"];
  const base = `/meetings/${meetingId}/room`;
  const recipes = useQuery({ queryKey: ["recipes", "live"], queryFn: () => fetchApi<AssistantRecipe[]>("/agent/recipes?scope=live") });
  const cards = useQuery({ queryKey: key, queryFn: () => fetchApi<Card[]>(base + "/cards") });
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

  return <div className="space-y-4">
    <p className="text-sm text-ink-muted">{t("ai_private")}</p>
    <div className="flex flex-wrap gap-2">{filterRecipes(recipes.data ?? [], question.startsWith("/") ? question : "").map((recipe) =>
      <Button key={recipe.id} size="sm" variant="secondary" disabled={busy}
        onClick={() => void ask(recipe[locale === "vi" ? "label_vi" : "label_en"], recipe.id)}>{recipe[locale === "vi" ? "label_vi" : "label_en"]}</Button>)}</div>
    {cards.data?.map((card) => <article key={card.id} className="rounded-xl border border-line bg-white p-4">
      <div className="flex justify-between"><h3 className="font-medium">{t(card.kind === "memory" ? "card_memory" : "card_turn")}</h3>
        <Button size="sm" variant="ghost" onClick={() => mutate.mutate({ suffix: `/cards/${card.id}:dismiss`, body: {} })}>{t("dismiss")}</Button></div>
      {card.payload.text && <p>{card.payload.text}</p>}
      {card.payload.source_meeting_id && <Link className="text-sm underline"
        href={`/meetings/${card.payload.source_meeting_id}${card.payload.segment_order == null ? "" : `?line=${card.payload.segment_order}`}`}>
        {locale === "vi" ? "Mở cuộc họp nguồn" : "Open source meeting"}
      </Link>}
      {[card.payload.first, ...(card.payload.commitments ?? []), ...(card.payload.questions ?? [])]
        .filter((excerpt): excerpt is CardExcerpt => !!excerpt)
        .filter((excerpt, index, list) => list.findIndex((item) => item?.segment_order === excerpt.segment_order) === index)
        .map((excerpt) => <p key={excerpt.segment_order} className="mt-1 text-sm">
          <button type="button" className="mr-2 underline" onClick={() => jump(excerpt.segment_order)}>
            S{excerpt.segment_order}
          </button>{excerpt.text}
        </p>)}
      {canShare && !!card.payload.commitments?.length &&
        <Button size="sm" variant="secondary" loading={createTasks.isPending}
          onClick={() => createTasks.mutate(card.id)}>{t("make_task")}</Button>}
    </article>)}
    {cardProposal && <MeetingProposalCard key={cardProposal.id} proposal={cardProposal} />}
    {proposals.data?.filter((proposal) => proposal.id !== cardProposal?.id && (proposal.kind === "task_create" || proposal.kind === "agenda_set")).map((proposal) =>
      <MeetingProposalCard key={proposal.id} proposal={proposal} />)}
    {turn && <article className="space-y-3 rounded-xl border border-line bg-white p-4">
      <h3 className="font-medium">{turn.question}</h3>
      <p className="whitespace-pre-wrap break-words">{turn.text}</p>
      {turn.citations.map((source) => source.segment_order != null && <button type="button" key={source.label}
        className="mr-2 rounded border border-line px-2 text-sm" onClick={() => jump(source.segment_order!)}>{source.label}</button>)}
      {canShare && messageId && !busy && <Button size="sm" variant="secondary"
        onClick={() => mutate.mutate({ suffix: "/ai:share", body: { message_id: messageId } })}>{t("share_chat")}</Button>}
    </article>}
    {(error || turn?.error || createTasks.error || mutate.error || cards.error || recipes.error) && <p role="alert" className="text-danger-ink">
      {error || turn?.error || getErrorMessage(createTasks.error || mutate.error || cards.error || recipes.error, t("ask"))}
    </p>}
    <form className="flex gap-2" onSubmit={submit}>
      <input className="min-w-0 flex-1 rounded-lg border border-line px-3 py-2" aria-label={t("ai_compose_ph")}
        placeholder={t("ai_compose_ph")} maxLength={4000} value={question} onChange={(event) => setQuestion(event.target.value)} />
      <Button type="submit" loading={busy} disabled={!question.trim()}>{t("send")}</Button>
    </form>
  </div>;
}
