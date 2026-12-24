"use client";

import React, { useCallback, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ReviewTasksDialog } from "@/components/meeting-centric/ReviewTasksDialog";
import { Bot, Plus, Send, Sparkles, Square, X } from "lucide-react";
import { AssistantCards } from "@/components/assistant/AssistantCards";
import { ConversationMenu } from "@/components/assistant/ConversationMenu";
import { Button } from "@/components/ui/Button";
import { Alert } from "@/components/ui/Alert";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Field";
import { Spinner } from "@/components/ui/Spinner";
import { UndoToast } from "@/components/ui/UndoToast";
import { useAgentActions } from "@/hooks/useAgentActions";
import { useAssistant } from "@/hooks/useAssistant";
import { useChangeSets } from "@/hooks/useChangeSets";
import { pendingConversation } from "@/hooks/useTurnStream";
import { useAuth } from "@/lib/auth-context";
import { useConversations } from "@/hooks/useConversations";
import { useStickToBottom } from "@/hooks/useStickToBottom";
import { fetchApi, getErrorMessage, isApiError } from "@/lib/api/client";
import type { AssistantUiContext, Citation, Conversation, Meeting } from "@/types/api";
import { Avatar, Bubble, CitationChips, CitationText, LiveTurnView, UngroundedNotice } from "./AssistantMessages";
import { BatchProposalCard } from "./BatchProposalCard";
import { ContinueProofreadCard } from "./ContinueProofreadCard";
import { ProposalCard } from "./ProposalCard";
import { uncheckedRanges } from "@/lib/proposal-followup";

interface AssistantPaneProps {
  meetingId: string;
  canUseAgentTools: boolean;
  onCitation: (citation: Citation) => void;
  getUiContext?: () => AssistantUiContext;
  /** Transcript segments the user added to the question's context. */
  selection?: AssistantContextItem[];
  /** The segment being played, offered as one-click context; never attached on its own. */
  suggestion?: AssistantContextItem | null;
  onAddContext?: (id: string) => void;
  onRemoveContext?: (id: string) => void;
  onClearContext?: () => void;
}

/** A transcript segment shown as context: its id and a short label such as "Người nói 1 01:09". */
export interface AssistantContextItem {
  id: string;
  label: string;
}

const NO_CONTEXT: AssistantContextItem[] = [];

interface AppliedChange {
  changeSetId: string | null;
}

const QUESTION_SUGGESTIONS = ["Tóm tắt những nội dung chính trong bản ghi?"];
const TOOL_SUGGESTIONS = [
  "Đổi tên Speaker 1 thành Linh",
  "Xuất nội dung bản ghi dạng DOCX",
];

/**
 * Meeting assistant: streamed answers with citations, tool activity, and proposals to approve.
 *
 * The assistant never edits on its own. Proposals appear as cards under the conversation;
 * approving one applies it and shows an undo toast.
 *
 * Nothing is attached to a question unless the user chose it: the segment being played is only
 * suggested above the input with a plus button, and segments picked in the transcript appear as
 * removable chips.
 *
 * @param props - Meeting identifier, whether the caller's plan includes the assistant's
 *   tools, the callback that seeks the audio, a function returning the UI context to send (the
 *   selected segments), the selection and the playing-segment suggestion with their callbacks.
 * @returns The assistant pane.
 */
export function AssistantPane(props: AssistantPaneProps) {
  const { user } = useAuth();
  const [conversationId, setConversationId] = useState<string | null>(() =>
    pendingConversation(user ? `assistant-retry:${user.id}:meeting:${props.meetingId}` : undefined)
  );
  const [historyRequested, setHistoryRequested] = useState(false);
  const conversations = useConversations("meeting", props.meetingId, historyRequested);

  const startNewChat = (): void => {
    conversations.create.mutate(undefined, { onSuccess: (conversation) => setConversationId(conversation.id) });
  };
  const remove = (conversation: Conversation): void => {
    conversations.remove.mutate(conversation.id, {
      onSuccess: () => {
        if (conversation.id === conversationId) setConversationId(null);
      },
    });
  };

  return (
    <ConversationPane
      key={conversationId ?? "latest"}
      conversationId={conversationId}
      menu={
        <ConversationMenu
          conversations={conversations.conversations}
          isLoading={conversations.isLoading}
          activeId={conversationId}
          onOpen={() => setHistoryRequested(true)}
          onSelect={(conversation) => setConversationId(conversation.id)}
          onNew={startNewChat}
          onDelete={remove}
        />
      }
      {...props}
    />
  );
}

interface ConversationPaneProps extends AssistantPaneProps {
  conversationId: string | null;
  menu: React.ReactNode;
}

function ConversationPane({
  meetingId,
  conversationId,
  menu,
  canUseAgentTools,
  onCitation,
  getUiContext,
  selection = NO_CONTEXT,
  suggestion = null,
  onAddContext,
  onRemoveContext,
  onClearContext,
}: ConversationPaneProps) {
  const assistant = useAssistant(meetingId, conversationId);
  const actions = useAgentActions(meetingId, canUseAgentTools);
  const suggestions = canUseAgentTools
    ? [...QUESTION_SUGGESTIONS, ...TOOL_SUGGESTIONS]
    : QUESTION_SUGGESTIONS;
  const history = useChangeSets(meetingId, false);
  const [question, setQuestion] = useState("");
  const [review, setReview] = useState<{ ids: string[]; gcal: boolean }>();
  const reviewMeeting = useQuery({
    queryKey: ["review-task-meeting", meetingId],
    queryFn: () => fetchApi<Meeting>(`/meetings/${meetingId}`),
    enabled: !!review,
  });
  const [applied, setApplied] = useState<AppliedChange | null>(null);
  const [cardError, setCardError] = useState<{ id: string; message: string; retryPrompt?: string } | null>(null);
  const [activeAction, setActiveAction] = useState<string | null>(null);
  const [dismissedFollowUps, setDismissedFollowUps] = useState<ReadonlySet<string>>(new Set());

  const { ref: scrollRef, onScroll: onListScroll, pin: pinToEnd } = useStickToBottom<HTMLDivElement>([
    assistant.messages.length,
    assistant.liveTurn,
    actions.proposals.length,
    actions.latestApplied?.id,
    cardError,
  ]);

  const dismissToast = useCallback(() => setApplied(null), []);

  const send = (text: string): void => {
    const trimmed = text.trim();
    if (!trimmed || assistant.isStreaming) return;
    setQuestion("");
    pinToEnd();
    void assistant.send(trimmed, getUiContext?.());
  };

  const approve = (actionId: string, edits?: Parameters<typeof actions.approve.mutate>[0]["edits"]): void => {
    const source = actions.proposals.find((proposal) => proposal.id === actionId)?.payload.request_turn_id;
    const retryPrompt = assistant.messages.find((message) => message.id === source && message.role === "user")?.content;
    setActiveAction(actionId);
    setCardError(null);
    actions.approve.mutate(
      { actionId, edits },
      {
        onSuccess: (action) => {
          setApplied({ changeSetId: action.change_set_id });
        },
        onError: (error) => {
          const stale = isApiError(error) && ["PROPOSAL_STALE", "PROPOSAL_EXPIRED"].includes(error.code ?? "");
          setCardError({
            id: actionId,
            message: getErrorMessage(error, "Không thể áp dụng đề xuất."),
            retryPrompt: stale && retryPrompt && !retryPrompt.startsWith("[Nội dung trước khi che") ? retryPrompt : undefined,
          });
        },
        onSettled: () => setActiveAction(null),
      }
    );
  };

  const reject = (actionId: string): void => {
    setActiveAction(actionId);
    actions.reject.mutate(actionId, {
      onError: (error) =>
        setCardError({ id: actionId, message: getErrorMessage(error, "Không thể từ chối đề xuất.") }),
      onSettled: () => setActiveAction(null),
    });
  };

  const undo = (): void => {
    if (!applied?.changeSetId) return;
    history.revert.mutate(applied.changeSetId, { onSettled: () => setApplied(null) });
  };

  const followUpRanges =
    actions.latestApplied && !dismissedFollowUps.has(actions.latestApplied.id) && actions.proposals.length === 0
      ? uncheckedRanges(actions.latestApplied)
      : [];
  const dismissFollowUp = (): void => {
    const id = actions.latestApplied?.id;
    if (id) setDismissedFollowUps((current) => new Set(current).add(id));
  };

  const { messages, liveTurn, isLoadingHistory, historyError } = assistant;
  const isEmpty = !isLoadingHistory && messages.length === 0 && !liveTurn;
  const placeholder = canUseAgentTools ? "Hỏi hoặc nhờ chỉnh sửa" : "Đặt câu hỏi về bản ghi";

  return (
    <Card padded={false} className="flex h-full max-h-[700px] flex-col overflow-hidden rounded-none shadow-none lg:max-h-none">
      <div className="flex items-center gap-2.5 border-b border-line px-5 py-3">
        <Bot aria-hidden="true" className="h-4 w-4 text-ink-muted" />
        <h3 className="flex-1 text-sm font-medium text-ink">Trợ lý bản ghi</h3>
        {menu}
      </div>

      <div ref={scrollRef} onScroll={onListScroll} className="flex-1 space-y-4 overflow-y-auto p-4">
        {isLoadingHistory && (
          <div className="flex justify-center py-6 text-ink-muted">
            <Spinner className="h-5 w-5" />
          </div>
        )}

        {historyError && (
          <p className="text-sm font-medium text-danger-ink">
            {getErrorMessage(historyError, "Không thể tải lịch sử trợ lý.")}
          </p>
        )}

        {isEmpty && (
          <div className="space-y-4 py-6">
            <div className="text-center">
              <span className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-surface text-ink-muted">
                <Sparkles aria-hidden="true" className="h-5 w-5" />
              </span>
              <p className="text-sm font-medium text-ink">
                {canUseAgentTools ? "Hỏi hoặc nhờ chỉnh sửa" : "Đặt câu hỏi về bản ghi"}
              </p>
            </div>
            <div className="space-y-2 pt-2">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => send(suggestion)}
                  className="w-full rounded-xl bg-white p-3 text-left text-sm text-ink-soft shadow-hairline transition-shadow hover:bg-surface hover:shadow-hairline-hover"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages
          .filter((message) => message.role !== "tool" && message.id !== assistant.pendingTurnId)
          .map((message) => {
            const role = message.role === "user" ? "user" : "assistant";
            return (
              <div key={message.id} className={role === "user" ? "flex justify-end gap-2.5" : "flex gap-2.5"}>
                {role === "assistant" && <Avatar role="assistant" />}
                <Bubble role={role} isError={message.status === "error"}>
                  <CitationText
                    text={message.content}
                    citations={message.citations}
                    onCitation={onCitation}
                    cards={message.blocks}
                  />
                  <AssistantCards cards={(message.blocks ?? []).filter((card) => message.content.includes(`[${card.label}]`))} />
                  <CitationChips text={message.content} citations={message.citations} onCitation={onCitation} />
                  {message.status === "cancelled" && (
                    <p className="mt-1.5 text-xs text-ink-muted">Câu trả lời đã bị gián đoạn.</p>
                  )}
                  {role === "assistant" && message.status === "ok" && (
                    <UngroundedNotice grounded={message.grounded} />
                  )}
                </Bubble>
                {role === "user" && <Avatar role="user" />}
              </div>
            );
          })}

        {assistant.recovered && (
          <p role="status" className="text-sm text-ink-muted">Đã tải lại kết quả đã lưu của lượt này.</p>
        )}

        {liveTurn && <LiveTurnView
            turn={liveTurn}
            onCitation={onCitation}
            onDismissError={assistant.dismissError}
            onRetry={assistant.retry}
          />}

        {cardError && !actions.proposals.some((proposal) => proposal.id === cardError.id) && (
          <Alert action={
            cardError.retryPrompt ? (
              <Button size="sm" onClick={() => {
                setQuestion(cardError.retryPrompt ?? "");
                setCardError(null);
              }}>Dùng lại yêu cầu</Button>
            ) : <Button size="sm" onClick={() => setCardError(null)}>Đóng</Button>
          }>
            {cardError.message}
          </Alert>
        )}

        {actions.proposals.length > 0 && (
          <section className="space-y-2.5 pt-1">
            <h4 className="text-[13px] font-medium text-ink-soft">
              Đề xuất chờ duyệt ({actions.proposals.length})
            </h4>
            {actions.proposals.map((proposal) =>
              proposal.kind === "transcript_ops_batch" ? (
                <BatchProposalCard
                  key={proposal.id}
                  meetingId={meetingId}
                  proposal={proposal}
                  busy={activeAction === proposal.id}
                  error={cardError?.id === proposal.id ? cardError.message : null}
                  onApprove={approve}
                  onReject={reject}
                />
              ) : (
                <ProposalCard
                  key={proposal.id}
                  proposal={proposal}
                  busy={activeAction === proposal.id}
                  error={cardError?.id === proposal.id ? cardError.message : null}
                  onApprove={approve}
                  onReject={reject}
                  onReview={(ids, channels) => setReview({ ids, gcal: channels.gcal })}
                />
              )
            )}
          </section>
        )}

        {followUpRanges.length > 0 && !liveTurn && (
          <ContinueProofreadCard
            ranges={followUpRanges}
            disabled={assistant.isStreaming}
            onContinue={(message) => {
              dismissFollowUp();
              send(message);
            }}
            onDismiss={dismissFollowUp}
          />
        )}
      </div>

      {review && <ReviewTasksDialog meetingId={meetingId} participants={reviewMeeting.data?.participants ?? []}
        focusIds={review.ids} initialCalendar={review.gcal} onClose={() => setReview(undefined)} />}

      {selection.length > 0 && (
        <div
          data-testid="assistant-selection"
          className="flex items-start justify-between gap-2 border-t border-line bg-surface px-4 py-1.5 text-xs text-ink-soft"
        >
          <div className="flex max-h-16 min-w-0 flex-1 flex-wrap items-center gap-1.5 overflow-y-auto">
            <span className="shrink-0">Đang chọn:</span>
            {selection.length === 1 ? (
              <span className="truncate">{selection[0].label}</span>
            ) : (
              selection.map((item) => (
                <span key={item.id} className="inline-flex items-center gap-1 rounded-full border border-line bg-white py-0.5 pl-2 pr-1">
                  <span className="truncate">{item.label}</span>
                  <button
                    type="button"
                    aria-label={`Bỏ ${item.label}`}
                    onClick={() => onRemoveContext?.(item.id)}
                    className="rounded-full p-0.5 hover:bg-surface"
                  >
                    <X aria-hidden="true" className="h-3 w-3" />
                  </button>
                </span>
              ))
            )}
          </div>
          <button
            type="button"
            aria-label={selection.length === 1 ? "Bỏ ngữ cảnh đang chọn" : "Bỏ tất cả ngữ cảnh đang chọn"}
            onClick={onClearContext}
            className="shrink-0 rounded-full p-0.5 hover:bg-white"
          >
            <X aria-hidden="true" className="h-3 w-3" />
          </button>
        </div>
      )}

      {suggestion && onAddContext && (
        <div
          data-testid="assistant-suggestion"
          className="flex items-center justify-between gap-2 border-t border-line bg-surface px-4 py-1.5 text-xs text-ink-soft"
        >
          <span className="truncate">Gợi ý: {suggestion.label}</span>
          <button
            type="button"
            aria-label={`Thêm ${suggestion.label} vào ngữ cảnh`}
            title="Thêm vào ngữ cảnh câu hỏi"
            onClick={() => onAddContext(suggestion.id)}
            className="shrink-0 rounded-full border border-line-strong bg-white p-0.5 text-ink-muted hover:border-brand hover:bg-brand-light hover:text-brand"
          >
            <Plus aria-hidden="true" className="h-3 w-3" />
          </button>
        </div>
      )}

      <form
        onSubmit={(event) => {
          event.preventDefault();
          send(question);
        }}
        className="flex items-center gap-2 border-t border-line p-3"
      >
        <Input
          type="text"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder={placeholder}
          className="flex-1 rounded-full bg-surface px-4"
        />
        {assistant.isStreaming ? (
          <Button type="button" variant="danger" size="icon" aria-label="Dừng" onClick={assistant.stop}>
            <Square aria-hidden="true" className="h-3.5 w-3.5 fill-current" />
          </Button>
        ) : (
          <Button type="submit" variant="primary" size="icon" aria-label="Gửi" disabled={!question.trim()}>
            <Send aria-hidden="true" className="h-4 w-4" />
          </Button>
        )}
      </form>

      {applied && (
        <UndoToast
          message="Đã áp dụng thay đổi"
          isUndoing={history.revert.isPending}
          onUndo={applied.changeSetId ? undo : undefined}
          onDismiss={dismissToast}
        />
      )}
    </Card>
  );
}
