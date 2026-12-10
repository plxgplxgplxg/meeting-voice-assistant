"use client";

import React, { useState } from "react";
import { History, Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { MenuItem, PopoverPanel } from "@/components/ui/Popover";
import { Spinner } from "@/components/ui/Spinner";
import type { Conversation } from "@/types/api";

interface ConversationMenuProps {
  conversations: Conversation[];
  isLoading: boolean;
  activeId: string | null;
  /** Show the recording a conversation belongs to; useful in the workspace-wide history. */
  showMeeting?: boolean;
  onSelect: (conversation: Conversation) => void;
  onNew: () => void;
  onDelete: (conversation: Conversation) => void;
  onOpen?: () => void;
}

function formatWhen(value: string): string {
  const date = new Date(value);
  return `${String(date.getDate()).padStart(2, "0")}/${String(date.getMonth() + 1).padStart(2, "0")}`;
}

/**
 * New chat button and history popover of assistant conversations.
 *
 * @param props - The conversations, the active one and the callbacks for select, new and delete.
 * @returns The two controls, to place in a header.
 */
export function ConversationMenu({
  conversations,
  isLoading,
  activeId,
  showMeeting = false,
  onSelect,
  onNew,
  onDelete,
  onOpen,
}: ConversationMenuProps) {
  const [open, setOpen] = useState(false);
  const toggle = (): void => {
    if (!open) onOpen?.();
    setOpen((value) => !value);
  };

  return (
    <div className="relative flex items-center gap-1">
      <Button size="icon" variant="ghost" aria-label="Cuộc trò chuyện mới" title="Cuộc trò chuyện mới" onClick={onNew}>
        <Plus aria-hidden="true" className="h-4 w-4" />
      </Button>
      <Button
        size="icon"
        variant="ghost"
        aria-label="Lịch sử trò chuyện"
        title="Lịch sử trò chuyện"
        aria-expanded={open}
        onClick={toggle}
      >
        <History aria-hidden="true" className="h-4 w-4" />
      </Button>
      {open && (
        <PopoverPanel className="right-0 top-full max-h-80 w-72 overflow-y-auto" role="menu" data-testid="conversation-history">
          {isLoading && (
            <div className="flex justify-center py-4 text-ink-muted">
              <Spinner className="h-4 w-4" />
            </div>
          )}
          {!isLoading && conversations.length === 0 && (
            <p className="px-3 py-2 text-sm text-ink-muted">Chưa có cuộc trò chuyện nào</p>
          )}
          {conversations.map((conversation) => (
            <div key={conversation.id} className="group flex items-center gap-1">
              <MenuItem
                selected={conversation.id === activeId}
                onClick={() => {
                  onSelect(conversation);
                  setOpen(false);
                }}
                className="min-w-0 flex-1 flex-col items-start gap-0.5"
              >
                <span className="w-full truncate">{conversation.title ?? "Cuộc trò chuyện mới"}</span>
                <span className="w-full truncate text-xs text-ink-muted">
                  {showMeeting && conversation.meeting ? `${conversation.meeting.title} · ` : ""}
                  {conversation.project_id ? `${conversation.project_name ?? "Dự án không còn truy cập được"} · ` : ""}
                  {formatWhen(conversation.last_message_at)}
                </span>
              </MenuItem>
              <button
                type="button"
                aria-label={`Xóa ${conversation.title ?? "cuộc trò chuyện"}`}
                onClick={() => onDelete(conversation)}
                className="rounded-full p-1.5 text-ink-faint opacity-0 hover:bg-surface hover:text-danger focus-visible:opacity-100 group-hover:opacity-100"
              >
                <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </PopoverPanel>
      )}
    </div>
  );
}
