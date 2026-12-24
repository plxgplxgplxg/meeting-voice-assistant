"use client";

import { useI18n } from "@/lib/i18n/I18nProvider";
import { MeetingProposalCard } from "@/components/meeting-centric/MeetingProposalCard";
import { fetchApi } from "@/lib/api";
import { filterRecipes, type AssistantRecipe } from "@/lib/assistant-recipes";
import type { AgentAction } from "@/types/api";
import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Send, Sparkles, Square, X } from "lucide-react";
import { ConversationMenu } from "@/components/assistant/ConversationMenu";
import { Avatar, Bubble, CitationChips, CitationText, LiveTurnView, UngroundedNotice } from "@/components/meeting/AssistantMessages";
import { AssistantCards } from "@/components/assistant/AssistantCards";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Field";
import { Spinner } from "@/components/ui/Spinner";
import { useConversations } from "@/hooks/useConversations";
import { useProjects } from "@/hooks/useProjects";
import { useStickToBottom } from "@/hooks/useStickToBottom";
import { pendingConversation } from "@/hooks/useTurnStream";
import { useAuth } from "@/lib/auth-context";
import { useWorkspaceAssistant } from "@/hooks/useWorkspaceAssistant";
import { getErrorMessage, isApiError } from "@/lib/api/client";
import { getConversation } from "@/lib/api/conversations";
import { queryKeys } from "@/lib/query-keys";
import { citationHref } from "@/lib/deep-links";
import type { Citation, Conversation } from "@/types/api";

const SUGGESTIONS = [
  "Tuần trước có những việc gì cần làm?",
  "Những bản ghi nào liên quan đến công việc nội bộ?",
  "Tìm các quyết định quan trọng trong tháng này",
];

const LIBRARY_SCOPE = "Tất cả bản ghi có quyền xem";
const PROJECT_UNAVAILABLE = "Bạn không còn quyền truy cập dự án này.";

function Thread({
  conversationId, projectName, onNew, initialQuestion = "",
}: {
  conversationId: string;
  projectName: string | null;
  onNew: () => void;
  initialQuestion?: string;
}): React.JSX.Element {
  const router = useRouter();
  const { locale } = useI18n();
  const assistant = useWorkspaceAssistant(conversationId);
  const proposals = useQuery({
    queryKey: ["workspace-proposals", conversationId],
    queryFn: () => fetchApi<AgentAction[]>(`/conversations/${conversationId}/proposals`),
  });
  const queries = useQueryClient();
  useEffect(() => {
    if (!assistant.isStreaming) void queries.invalidateQueries({ queryKey: ["workspace-proposals", conversationId] });
  }, [queries, conversationId, assistant.isStreaming]);
  const recipes = useQuery({
    queryKey: ["recipes", "many"],
    queryFn: () => fetchApi<AssistantRecipe[]>("/agent/recipes?scope=many"),
  });
  const [question, setQuestion] = useState(initialQuestion);
  const { ref: scrollRef, onScroll, pin } = useStickToBottom<HTMLDivElement>([
    assistant.messages.length,
    assistant.liveTurn,
  ]);

  const openCitation = (citation: Citation): void => {
    const href = citationHref(citation);
    if (href) router.push(href);
  };

  const send = (text: string, recipe?: AssistantRecipe): void => {
    const trimmed = text.trim();
    if (!trimmed || assistant.isStreaming) return;
    setQuestion("");
    pin();
    void assistant.send(trimmed, recipe?.id);
  };

  const { messages, liveTurn, isLoadingHistory, historyError } = assistant;
  const isEmpty = !isLoadingHistory && messages.length === 0 && !liveTurn;
  const menuItems = recipes.data && (question.startsWith("/")
    ? filterRecipes(recipes.data, question) : isEmpty ? recipes.data : []);
  const recipeLabel = (recipe: AssistantRecipe) => locale === "vi" ? recipe.label_vi : recipe.label_en;
  if (isApiError(historyError) && historyError.code === "ASSISTANT_PROJECT_UNAVAILABLE") {
    return (
      <div className="space-y-3 px-4 py-5">
        <p role="alert" className="text-sm text-danger-ink">{PROJECT_UNAVAILABLE}</p>
        <Button onClick={onNew}>Cuộc trò chuyện mới</Button>
      </div>
    );
  }

  return (
    <>
      <p className="truncate border-b border-line px-4 py-2 text-sm text-ink-soft">
        Phạm vi: {projectName ?? LIBRARY_SCOPE}
      </p>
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
              <p className="text-sm font-medium text-ink">{projectName ? "Hỏi về bản ghi trong dự án" : "Hỏi về mọi bản ghi bạn có quyền xem"}</p>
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
        {!!menuItems?.length && <ul className="flex flex-wrap gap-2">{menuItems.map((recipe) =>
          <li key={recipe.id}><Button variant="secondary" size="sm" type="button"
            onClick={() => send(recipeLabel(recipe), recipe)}>{recipeLabel(recipe)}</Button></li>)}</ul>}
        {messages
          .filter((message) => message.role !== "tool" && message.id !== assistant.pendingTurnId)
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
                  <CitationChips text={message.content} citations={message.citations} onCitation={openCitation} />
                  {message.status === "cancelled" && (
                    <p className="mt-1.5 text-xs text-ink-muted">Câu trả lời đã bị gián đoạn.</p>
                  )}
                  {role === "assistant" && message.status === "ok" && <UngroundedNotice grounded={message.grounded} />}
                </Bubble>
                {role === "user" && <Avatar role="user" />}
              </div>
            );
          })}
        {proposals.data?.map((proposal) => <MeetingProposalCard key={proposal.id} proposal={proposal} />)}
        {assistant.recovered && (
          <p role="status" className="text-sm text-ink-muted">Đã tải lại kết quả đã lưu của lượt này.</p>
        )}

        {liveTurn && (
          <LiveTurnView
            turn={liveTurn}
            onCitation={openCitation}
            onDismissError={assistant.dismissError}
            onRetry={assistant.retry}
          />
        )}
      </div>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          const selected = question.startsWith("/") ? menuItems?.[0] : undefined;
          if (selected) send(recipeLabel(selected), selected);
          else send(question);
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
export function WorkspaceAssistant({ onClose, initialQuestion, meetingIds, initialProject, standalone = false }: {
  onClose?: () => void; initialQuestion?: string; meetingIds?: string[]; initialProject?: string; standalone?: boolean;
}): React.JSX.Element {
  const { t } = useI18n();
  const Heading = standalone ? "h1" : "h2";
  const { user } = useAuth();
  const [conversationId, setConversationId] = useState<string | null>(() =>
    meetingIds?.length || initialProject ? null : pendingConversation(user ? `assistant-retry:${user.id}:workspace` : undefined)
  );
  const [historyRequested, setHistoryRequested] = useState(false);
  const conversations = useConversations("workspace", null, historyRequested);

  const [choosingScope, setChoosingScope] = useState(false);
  const [selectedProject, setSelectedProject] = useState("");
  const projects = useProjects();
  const queryClient = useQueryClient();
  const metadata = useQuery({
    queryKey: queryKeys.conversation(conversationId ?? ""),
    queryFn: ({ queryKey }) => getConversation(queryKey[2]),
    enabled: conversationId !== null,
  });
  const active = metadata.data;
  const openConversation = (conversation: Conversation): void => {
    queryClient.setQueryData(queryKeys.conversation(conversation.id), conversation);
    setConversationId(conversation.id);
    setChoosingScope(false);
  };
  const openScopePicker = (): void => {
    conversations.create.reset();
    setSelectedProject("");
    setChoosingScope(true);
  };
  const createChat = (projectId?: string): void => {
    conversations.create.mutate(projectId, { onSuccess: openConversation });
  };
  const started = useRef(conversationId !== null);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (meetingIds?.length) conversations.create.mutate({ meetingIds }, { onSuccess: openConversation });
    else createChat(initialProject);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const remove = (conversation: Conversation): void => {
    conversations.remove.mutate(conversation.id, {
      onSuccess: () => {
        if (conversation.id === conversationId) {
          setConversationId(null);
          openScopePicker();
        }
      },
    });
  };

  return (
    <Card padded={false} className="flex h-full flex-col overflow-hidden">
      <div className="flex items-center gap-2.5 border-b border-line px-5 py-3">
        <Sparkles aria-hidden="true" className="h-4 w-4 text-ink-muted" />
        <Heading className="flex-1 text-sm font-medium text-ink">{t("nav_assistant")}</Heading>
        <ConversationMenu
          conversations={conversations.conversations}
          isLoading={conversations.isLoading}
          activeId={conversationId}
          showMeeting
          onOpen={() => setHistoryRequested(true)}
          onSelect={openConversation}
          onNew={openScopePicker}
          onDelete={remove}
        />
        {onClose && (
          <Button size="icon" variant="ghost" aria-label="Đóng trợ lý" title="Đóng" onClick={onClose}>
            <X aria-hidden="true" className="h-4 w-4" />
          </Button>
        )}
      </div>
      {choosingScope || conversations.create.isError ? (
        <form className="space-y-3 px-4 py-5" onSubmit={(event) => {
          event.preventDefault();
          createChat(selectedProject || undefined);
        }}>
          <label className="block text-sm font-medium" htmlFor="assistant-project-scope">Phạm vi tra cứu</label>
          <select
            id="assistant-project-scope"
            className="w-full rounded-xl border border-line bg-white px-3 py-2 text-sm"
            value={selectedProject}
            onChange={(event) => setSelectedProject(event.target.value)}
          >
            <option value="">{LIBRARY_SCOPE}</option>
            {projects.data?.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
          </select>
          {projects.isError && (
            <p className="text-sm text-danger-ink" role="alert">Không thể tải danh sách dự án.</p>
          )}
          {conversations.create.isError && (
            <p className="text-sm text-danger-ink" role="alert">
              {getErrorMessage(conversations.create.error, "Không thể tạo cuộc trò chuyện.")}
            </p>
          )}
          <div className="flex gap-2">
            <Button type="submit" variant="primary" disabled={conversations.create.isPending}>Bắt đầu trò chuyện</Button>
            {conversationId && <Button type="button" onClick={() => {
              conversations.create.reset();
              setChoosingScope(false);
            }}>Hủy</Button>}
          </div>
        </form>
      ) : metadata.isError || (active?.project_id && !active.project_name) ? (
        <div className="space-y-3 px-4 py-5">
          <p role="alert" className="text-sm text-danger-ink">
            {metadata.isError ? getErrorMessage(metadata.error, "Không thể mở cuộc trò chuyện.") : PROJECT_UNAVAILABLE}
          </p>
          <Button onClick={openScopePicker}>Cuộc trò chuyện mới</Button>
        </div>
      ) : active ? (
        <Thread key={active.id} conversationId={active.id} projectName={active.scope === "meeting_set" ? "Các cuộc họp được chọn" : active.project_name} onNew={openScopePicker} initialQuestion={initialQuestion} />
      ) : (
        <div className="flex flex-1 items-center justify-center text-ink-muted">
          <Spinner className="h-5 w-5" />
        </div>
      )}
    </Card>
  );
}
