"use client";

import React, { useCallback, useState } from "react";
import { Bot, Send, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Field";
import { Spinner } from "@/components/ui/Spinner";
import { UndoToast } from "@/components/ui/UndoToast";
import { useAgentActions } from "@/hooks/useAgentActions";
import { useAssistant } from "@/hooks/useAssistant";
import { useChangeSets } from "@/hooks/useChangeSets";
import { getErrorMessage } from "@/lib/api";
import { Avatar, Bubble, CitationChips, LiveTurnView, UngroundedNotice } from "./AssistantMessages";
import { ProposalCard } from "./ProposalCard";

interface AssistantPaneProps {
  meetingId: string;
  canUseAgentTools: boolean;
  onSeek: (seconds: number) => void;
}

interface AppliedChange {
  changeSetId: string;
}

const QUESTION_SUGGESTIONS = ["Tóm tắt các quyết định quan trọng nhất trong cuộc họp?"];
const TOOL_SUGGESTIONS = [
  "Đổi tên Speaker 1 thành Linh",
  "Tạo biên bản cuộc họp dạng docx",
];

/**
 * Meeting assistant: streamed answers with citations, tool activity, and proposals to approve.
 *
 * The assistant never edits on its own. Proposals appear as cards under the conversation;
 * approving one applies it and shows an undo toast.
 *
 * @param props - Meeting identifier, whether the caller's plan includes the assistant's
 *   tools, and the callback that seeks the audio.
 * @returns The assistant pane.
 */
export function AssistantPane({ meetingId, canUseAgentTools, onSeek }: AssistantPaneProps) {
  const assistant = useAssistant(meetingId);
  const actions = useAgentActions(meetingId, canUseAgentTools);
  const suggestions = canUseAgentTools
    ? [...QUESTION_SUGGESTIONS, ...TOOL_SUGGESTIONS]
    : QUESTION_SUGGESTIONS;
  const history = useChangeSets(meetingId, false);
  const [question, setQuestion] = useState("");
  const [applied, setApplied] = useState<AppliedChange | null>(null);
  const [cardError, setCardError] = useState<{ id: string; message: string } | null>(null);
  const [activeAction, setActiveAction] = useState<string | null>(null);

  const dismissToast = useCallback(() => setApplied(null), []);

  const send = (text: string): void => {
    const trimmed = text.trim();
    if (!trimmed || assistant.isStreaming) return;
    setQuestion("");
    void assistant.send(trimmed);
  };

  const approve = (actionId: string, edits?: Parameters<typeof actions.approve.mutate>[0]["edits"]): void => {
    setActiveAction(actionId);
    setCardError(null);
    actions.approve.mutate(
      { actionId, edits },
      {
        onSuccess: (action) => {
          if (action.change_set_id) setApplied({ changeSetId: action.change_set_id });
        },
        onError: (error) =>
          setCardError({ id: actionId, message: getErrorMessage(error, "Không thể áp dụng đề xuất.") }),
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
    if (!applied) return;
    history.revert.mutate(applied.changeSetId, { onSettled: () => setApplied(null) });
  };

  const { messages, liveTurn, isLoadingHistory, historyError } = assistant;
  const isEmpty = !isLoadingHistory && messages.length === 0 && !liveTurn;
  const placeholder = canUseAgentTools ? "Hỏi hoặc nhờ chỉnh sửa" : "Đặt câu hỏi về cuộc họp";

  return (
    <Card padded={false} className="flex h-full max-h-[700px] flex-col overflow-hidden">
      <div className="flex items-center gap-2.5 border-b border-line px-5 py-4">
        <Bot aria-hidden="true" className="h-4 w-4 text-ink-muted" />
        <h3 className="text-sm font-medium text-ink">Trợ Lý Cuộc Họp</h3>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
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
                {canUseAgentTools ? "Hỏi hoặc nhờ chỉnh sửa" : "Đặt câu hỏi về cuộc họp"}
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
          .filter((message) => message.role !== "tool")
          .map((message) => {
            const role = message.role === "user" ? "user" : "assistant";
            return (
              <div key={message.id} className={role === "user" ? "flex justify-end gap-2.5" : "flex gap-2.5"}>
                {role === "assistant" && <Avatar role="assistant" />}
                <Bubble role={role} isError={message.status === "error"}>
                  <div className="whitespace-pre-wrap">{message.content}</div>
                  <CitationChips citations={message.citations} onSeek={onSeek} />
                  {role === "assistant" && message.status !== "error" && (
                    <UngroundedNotice grounded={message.grounded} />
                  )}
                </Bubble>
                {role === "user" && <Avatar role="user" />}
              </div>
            );
          })}

        {liveTurn && <LiveTurnView turn={liveTurn} onSeek={onSeek} onDismissError={assistant.dismissError} />}

        {actions.proposals.length > 0 && (
          <section className="space-y-2.5 pt-1">
            <h4 className="text-[13px] font-medium text-ink-soft">
              Đề xuất chờ duyệt ({actions.proposals.length})
            </h4>
            {actions.proposals.map((proposal) => (
              <ProposalCard
                key={proposal.id}
                proposal={proposal}
                busy={activeAction === proposal.id}
                error={cardError?.id === proposal.id ? cardError.message : null}
                onApprove={approve}
                onReject={reject}
              />
            ))}
          </section>
        )}
      </div>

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
        <Button
          type="submit"
          variant="primary"
          size="icon"
          aria-label="Gửi"
          disabled={!question.trim() || assistant.isStreaming}
        >
          <Send aria-hidden="true" className="h-4 w-4" />
        </Button>
      </form>

      {applied && (
        <UndoToast
          message="Đã áp dụng thay đổi"
          isUndoing={history.revert.isPending}
          onUndo={undo}
          onDismiss={dismissToast}
        />
      )}
    </Card>
  );
}
