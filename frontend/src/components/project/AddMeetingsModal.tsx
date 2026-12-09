"use client";

import React, { useMemo, useState } from "react";
import { FileAudio, Search } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Field";
import { Modal, ModalActions } from "@/components/ui/Modal";
import { Spinner } from "@/components/ui/Spinner";
import { useMeetings } from "@/hooks/useMeetings";
import { useLinkMeetings } from "@/hooks/useProjectWorkspace";
import { getErrorMessage } from "@/lib/api";
import { foldText } from "@/lib/text-fold";
import { cn } from "@/lib/utils";

interface AddMeetingsModalProps {
  projectId: string;
  /** Meetings already in the project; they are not offered again. */
  linkedMeetingIds: readonly string[];
  onClose: () => void;
}

/**
 * Pick meetings the user can edit and add them to a project.
 *
 * @param props - Target project, the meetings it already holds and the close handler.
 * @returns The dialog with a searchable, multi-select list.
 */
export function AddMeetingsModal({ projectId, linkedMeetingIds, onClose }: AddMeetingsModalProps) {
  const meetings = useMeetings(null);
  const link = useLinkMeetings();
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set());

  const candidates = useMemo(() => {
    const linked = new Set(linkedMeetingIds);
    const needle = foldText(query.trim());
    return (meetings.data ?? []).filter(
      (meeting) =>
        meeting.my_permission !== "view" &&
        !linked.has(meeting.id) &&
        (needle === "" || foldText(meeting.title).includes(needle))
    );
  }, [meetings.data, linkedMeetingIds, query]);

  const toggle = (id: string): void =>
    setSelected((current) => {
      const next = new Set(current);
      if (!next.delete(id)) next.add(id);
      return next;
    });

  const chosen = candidates.filter((meeting) => selected.has(meeting.id)).map((meeting) => meeting.id);

  const renderList = () => {
    if (meetings.isLoading) return <Spinner className="mx-auto text-ink-muted" />;
    if (meetings.isError) return <Alert>{getErrorMessage(meetings.error, "Không thể tải danh sách bản ghi.")}</Alert>;
    if (candidates.length === 0) {
      return (
        <p className="py-8 text-center text-sm text-ink-muted">
          {query ? "Không có bản ghi phù hợp." : "Không còn bản ghi nào để thêm."}
        </p>
      );
    }
    return (
      <ul className="max-h-72 divide-y divide-line overflow-y-auto rounded-xl border border-line">
        {candidates.map((meeting) => (
          <li key={meeting.id}>
            <label
              className={cn(
                "flex cursor-pointer items-center gap-3 px-3 py-2.5 hover:bg-surface/70",
                selected.has(meeting.id) && "bg-brand-light/50"
              )}
            >
              <input
                type="checkbox"
                className="h-4 w-4 shrink-0 cursor-pointer rounded border-line-strong accent-brand"
                checked={selected.has(meeting.id)}
                onChange={() => toggle(meeting.id)}
              />
              <FileAudio aria-hidden="true" className="h-4 w-4 shrink-0 text-ink-muted" />
              <span className="min-w-0 flex-1 truncate text-sm text-ink">{meeting.title}</span>
              <span className="shrink-0 text-xs text-ink-muted">
                {new Date(meeting.created_at).toLocaleDateString("vi-VN")}
              </span>
            </label>
          </li>
        ))}
      </ul>
    );
  };

  return (
    <Modal title="Thêm bản ghi vào dự án" size="lg" onClose={onClose}>
      <div className="space-y-3 pt-1">
        <Input
          type="text"
          leadingIcon={Search}
          aria-label="Tìm bản ghi"
          placeholder="Tìm theo tiêu đề"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        {link.isError && <Alert>{getErrorMessage(link.error, "Không thể thêm bản ghi vào dự án.")}</Alert>}
        {renderList()}
        <ModalActions>
          <Button variant="ghost" onClick={onClose}>
            Hủy
          </Button>
          <Button
            variant="primary"
            disabled={chosen.length === 0}
            loading={link.isPending}
            onClick={() => link.mutate({ projectId, meetingIds: chosen }, { onSuccess: onClose })}
          >
            {chosen.length > 0 ? `Thêm ${chosen.length} bản ghi` : "Thêm"}
          </Button>
        </ModalActions>
      </div>
    </Modal>
  );
}
