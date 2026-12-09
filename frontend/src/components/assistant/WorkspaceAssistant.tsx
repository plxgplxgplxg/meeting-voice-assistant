"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Send, Sparkles, Square, X } from "lucide-react";
import { ConversationMenu } from "@/components/assistant/ConversationMenu";
import { Avatar, Bubble, CitationChips, CitationText, LiveTurnView, UngroundedNotice } from "@/components/meeting/AssistantMessages";
import { AssistantCards } from "@/components/assistant/AssistantCards";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Field";
import { Spinner } from "@/components/ui/Spinner";
import { useConversations } from "@/hooks/useConversations";
import { useStickToBottom } from "@/hooks/useStickToBottom";
import { useWorkspaceAssistant } from "@/hooks/useWorkspaceAssistant";
import { getErrorMessage } from "@/lib/api";
import { citationHref } from "@/lib/deep-links";
import type { Citation, Conversation } from "@/types/api";

const SUGGESTIONS = [
  "Tuần trước có những việc gì cần làm?",
  "Những bản ghi nào liên quan đến công việc nội bộ?",
  "Tìm các quyết định quan trọng trong tháng này",
];

function Thread({ conversationId }: { conversationId: string }) {
  const router = useRouter();
  const assistant = useWorkspaceAssistant(conversationId);
  const [question, setQuestion] = useState("");
  const { ref: scrollRef, onScroll, pin } = useStickToBottom<HTMLDivElement>([
    assistant.messages.length,
    assistant.liveTurn,
  ]);

  const openCitation = (citation: Citation): void => {
    const href = citationHref(citation);
    if (href) router.push(href);
  };

  const send = (text: string): void => {
    const trimmed = text.trim();
    if (!trimmed || assistant.isStreaming) return;
    setQuestion("");
    pin();
    void assistant.send(trimmed);
  };

  const { messages, liveTurn, isLoadingHistory, historyError } = assistant;
  const isEmpty = !isLoadingHistory && messages.length === 0 && !liveTurn;

  return (
    <>
      <div ref={scrollRef} onScroll={onScroll} className="flex-1 space-y-4 overflow-y-auto p-4">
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
          <div className="space-y-4 py-8">
            <div className="text-center">
              <span className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-surface text-ink-muted">
                <Sparkles aria-hidden="true" className="h-5 w-5" />
              </span>
              <p className="text-sm font-medium text-ink">Hỏi về tất cả bản ghi của bạn</p>
            </div>
            <div className="mx-auto max-w-md space-y-2">
              {SUGGESTIONS.map((suggestion) => (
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
            const cards = (message.blocks ?? []).filter((card) => message.content.includes(`[${card.label}]`));
            return (
              <div key={message.id} className={role === "user" ? "flex justify-end gap-2.5" : "flex gap-2.5"}>
                {role === "assistant" && <Avatar role="assistant" />}
                <Bubble role={role} isError={message.status === "error"}>
                  <CitationText
                    text={message.content}
                    citations={message.citations}
                    onCitation={openCitation}
                    cards={message.blocks}
                  />
                  <AssistantCards cards={cards} />
                  <CitationChips citations={message.citations} onCitation={openCitation} />
                  {message.status === "cancelled" && (
                    <p className="mt-1.5 text-xs text-ink-muted">Bạn đã dừng câu trả lời này.</p>
                  )}
                  {role === "assistant" && message.status === "ok" && <UngroundedNotice grounded={message.grounded} />}
                </Bubble>
                {role === "user" && <Avatar role="user" />}
              </div>
            );
          })}
        {liveTurn && (
          <LiveTurnView
            turn={liveTurn}
            onCitation={openCitation}
            onDismissError={assistant.dismissError}
            onRetry={() => {
              assistant.dismissError();
              send(liveTurn.question);
            }}
          />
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
          placeholder="Hỏi về mọi bản ghi và công việc"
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
    </>
  );
}

/**
 * Assistant that answers across every recording of the user, with history and New chat.
 *
 * @param props - ``onClose`` adds a close button to the header, for use inside the floating popup.
 * @returns The workspace assistant panel, filling its container.
 */
export function WorkspaceAssistant({ onClose }: { onClose?: () => void }) {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [historyRequested, setHistoryRequested] = useState(false);
  const conversations = useConversations("workspace", null, historyRequested);

  const startNewChat = (): void => {
    conversations.create.mutate(undefined, { onSuccess: (created) => setConversationId(created.id) });
  };
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    startNewChat();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const remove = (conversation: Conversation): void => {
    conversations.remove.mutate(conversation.id, {
      onSuccess: () => {
        if (conversation.id === conversationId) setConversationId(null);
      },
    });
  };

  return (
    <Card padded={false} className="flex h-full flex-col overflow-hidden">
      <div className="flex items-center gap-2.5 border-b border-line px-5 py-3">
        <Sparkles aria-hidden="true" className="h-4 w-4 text-ink-muted" />
        <h2 className="flex-1 text-sm font-medium text-ink">Trợ Lý Không Gian Làm Việc</h2>
        <ConversationMenu
          conversations={conversations.conversations}
          isLoading={conversations.isLoading}
          activeId={conversationId}
          showMeeting
          onOpen={() => setHistoryRequested(true)}
          onSelect={(conversation) => setConversationId(conversation.id)}
          onNew={startNewChat}
          onDelete={remove}
        />
        {onClose && (
          <Button size="icon" variant="ghost" aria-label="Đóng trợ lý" title="Đóng" onClick={onClose}>
            <X aria-hidden="true" className="h-4 w-4" />
          </Button>
        )}
      </div>
      {conversationId ? (
        <Thread key={conversationId} conversationId={conversationId} />
      ) : (
        <div className="flex flex-1 items-center justify-center text-ink-muted">
          <Spinner className="h-5 w-5" />
        </div>
      )}
    </Card>
  );
}
