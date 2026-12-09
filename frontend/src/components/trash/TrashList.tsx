"use client";

import React, { useMemo, useState, type ReactNode } from "react";
import { RotateCcw, Search, Trash2, type LucideIcon } from "lucide-react";
import { Pagination } from "@/components/dashboard/Pagination";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Field";
import { UndoToast } from "@/components/ui/UndoToast";
import { getErrorMessage } from "@/lib/api";
import {
  buildTrashPage,
  daysRemaining,
  EXPIRING_SOON_DAYS,
  TRASH_RETENTION_DAYS,
  type TrashEntry,
  type TrashSortKey,
  type TrashTimeFilter,
} from "@/lib/trash-list";
import { cn } from "@/lib/utils";

const TIME_LABELS: Record<TrashTimeFilter, string> = {
  all: "Mọi lúc",
  today: "Xóa hôm nay",
  week: "Xóa trong 7 ngày",
  expiring: "Sắp bị xóa hẳn",
};

const SORT_LABELS: Record<TrashSortKey, string> = {
  deleted_desc: "Xóa gần nhất",
  deleted_asc: "Xóa lâu nhất",
  expiring: "Sắp hết hạn",
  title: "Tên A-Z",
};

const SELECT_CLASS =
  "h-10 rounded-xl border border-black/10 bg-white px-3 text-[13px] text-ink outline-none focus:border-ink/60 focus:ring-4 focus:ring-black/5";
const CHECKBOX_CLASS = "h-4 w-4 shrink-0 cursor-pointer rounded border-line-strong accent-brand";

interface TrashListProps<T extends TrashEntry> {
  /** Plural noun used in messages, e.g. "bản ghi". */
  noun: string;
  icon: LucideIcon;
  entries: readonly T[] | undefined;
  isLoading: boolean;
  error: unknown;
  onRetry: () => void;
  renderMeta?: (entry: T) => ReactNode;
  onRestore: (ids: string[]) => Promise<void>;
  onPurge: (ids: string[]) => Promise<void>;
}

type PendingPurge = { ids: string[]; all: boolean } | null;

/**
 * Trash list with search, deletion-time filter, sort, paging, multi-select, restore and
 * permanent delete (selected items or the whole trash), each destructive step confirmed.
 *
 * @param props - The entries, how to render their extra line and the restore/purge actions.
 * @returns The toolbar, the list and the confirmation dialog.
 */
export function TrashList<T extends TrashEntry>({
  noun,
  icon,
  entries,
  isLoading,
  error,
  onRetry,
  renderMeta,
  onRestore,
  onPurge,
}: TrashListProps<T>) {
  const [query, setQuery] = useState("");
  const [time, setTime] = useState<TrashTimeFilter>("all");
  const [sort, setSort] = useState<TrashSortKey>("deleted_desc");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set());
  const [pendingPurge, setPendingPurge] = useState<PendingPurge>(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const all = useMemo(() => entries ?? [], [entries]);
  const now = useMemo(() => new Date(), [entries]); // eslint-disable-line react-hooks/exhaustive-deps
  const listPage = useMemo(
    () => buildTrashPage(all, { query, time, sort, page }, now),
    [all, query, time, sort, page, now]
  );

  const selectedIds = useMemo(() => all.filter((entry) => selected.has(entry.id)).map((entry) => entry.id), [all, selected]);
  const pageIds = listPage.items.map((entry) => entry.id);
  const pageFullySelected = pageIds.length > 0 && pageIds.every((id) => selected.has(id));
  const canSelectAllMatching = pageFullySelected && listPage.total > pageIds.length && selectedIds.length < listPage.total;

  const changeFilter = (apply: () => void): void => {
    apply();
    setPage(1);
  };

  const toggle = (id: string): void =>
    setSelected((current) => {
      const next = new Set(current);
      if (!next.delete(id)) next.add(id);
      return next;
    });

  const togglePage = (): void =>
    setSelected((current) => {
      const next = new Set(current);
      for (const id of pageIds) {
        if (pageFullySelected) next.delete(id);
        else next.add(id);
      }
      return next;
    });

  const run = async (action: () => Promise<void>, doneMessage: string, fallback: string): Promise<void> => {
    setBusy(true);
    setFailure(null);
    try {
      await action();
      setSelected(new Set());
      setNotice(doneMessage);
    } catch (cause) {
      setFailure(getErrorMessage(cause, fallback));
    } finally {
      setBusy(false);
    }
  };

  const restore = (ids: string[]): Promise<void> =>
    run(() => onRestore(ids), `Đã khôi phục ${ids.length} ${noun}`, `Không thể khôi phục ${noun}.`);

  const confirmPurge = async (): Promise<void> => {
    if (!pendingPurge) return;
    const { ids } = pendingPurge;
    await run(() => onPurge(ids), `Đã xóa vĩnh viễn ${ids.length} ${noun}`, `Không thể xóa vĩnh viễn ${noun}.`);
    setPendingPurge(null);
  };

  const renderBody = (): ReactNode => {
    if (isLoading) return <div className="h-40 animate-pulse rounded-2xl bg-surface" aria-label="Đang tải" />;
    if (error) {
      return (
        <Alert action={<Button size="sm" onClick={onRetry}>Thử Lại</Button>}>
          {getErrorMessage(error, "Không thể tải thùng rác.")}
        </Alert>
      );
    }
    if (all.length === 0) return <EmptyState icon={icon} title="Thùng rác trống" />;
    if (listPage.total === 0) {
      return (
        <EmptyState
          icon={Search}
          title="Không có mục phù hợp"
          action={
            <Button
              onClick={() => {
                setQuery("");
                setTime("all");
                setPage(1);
              }}
            >
              Xóa bộ lọc
            </Button>
          }
        />
      );
    }

    return (
      <div className="space-y-3">
        <Card padded={false} className="overflow-hidden">
          <div className="flex flex-wrap items-center gap-3 border-b border-line bg-surface/60 px-4 py-2.5">
            <label className="flex cursor-pointer items-center gap-2.5 text-[13px] text-ink-soft">
              <input
                type="checkbox"
                className={CHECKBOX_CLASS}
                checked={pageFullySelected}
                onChange={togglePage}
                aria-label="Chọn tất cả trên trang"
              />
              {selectedIds.length > 0 ? `Đã chọn ${selectedIds.length}` : "Chọn tất cả"}
            </label>
            {canSelectAllMatching && (
              <Button size="sm" variant="ghost" onClick={() => setSelected(new Set(listPage.matchingIds))}>
                Chọn cả {listPage.total} mục
              </Button>
            )}
            {selectedIds.length > 0 && (
              <div className="ml-auto flex items-center gap-2">
                <Button size="sm" loading={busy} onClick={() => void restore(selectedIds)}>
                  <RotateCcw aria-hidden="true" className="h-3.5 w-3.5" />
                  Khôi phục
                </Button>
                <Button
                  size="sm"
                  variant="danger-outline"
                  disabled={busy}
                  onClick={() => setPendingPurge({ ids: selectedIds, all: false })}
                >
                  <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
                  Xóa vĩnh viễn
                </Button>
              </div>
            )}
          </div>
          <ul className="divide-y divide-line">
            {listPage.items.map((entry) => (
              <TrashRow
                key={entry.id}
                entry={entry}
                icon={icon}
                now={now}
                checked={selected.has(entry.id)}
                busy={busy}
                meta={renderMeta?.(entry)}
                onToggle={() => toggle(entry.id)}
                onRestore={() => void restore([entry.id])}
                onPurge={() => setPendingPurge({ ids: [entry.id], all: false })}
              />
            ))}
          </ul>
        </Card>
        {listPage.pageCount > 1 && (
          <Pagination
            page={listPage.page}
            pageCount={listPage.pageCount}
            total={listPage.total}
            onPageChange={setPage}
            noun={noun}
          />
        )}
      </div>
    );
  };

  const purgeCount = pendingPurge?.ids.length ?? 0;
  return (
    <div className="space-y-4">
      <Alert tone="info">
        {`Mục trong thùng rác được giữ ${TRASH_RETENTION_DAYS} ngày rồi tự động xóa vĩnh viễn. Khôi phục để dùng lại như cũ.`}
      </Alert>

      {all.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="w-full max-w-sm flex-1">
            <Input
              type="text"
              leadingIcon={Search}
              aria-label="Tìm trong thùng rác"
              placeholder="Tìm theo tên"
              value={query}
              onChange={(event) => changeFilter(() => setQuery(event.target.value))}
            />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Lọc theo thời gian xóa"
              className={SELECT_CLASS}
              value={time}
              onChange={(event) => changeFilter(() => setTime(event.target.value as TrashTimeFilter))}
            >
              {(Object.keys(TIME_LABELS) as TrashTimeFilter[]).map((key) => (
                <option key={key} value={key}>
                  {TIME_LABELS[key]}
                </option>
              ))}
            </select>
            <select
              aria-label="Sắp xếp"
              className={SELECT_CLASS}
              value={sort}
              onChange={(event) => changeFilter(() => setSort(event.target.value as TrashSortKey))}
            >
              {(Object.keys(SORT_LABELS) as TrashSortKey[]).map((key) => (
                <option key={key} value={key}>
                  {SORT_LABELS[key]}
                </option>
              ))}
            </select>
            <Button
              variant="danger-outline"
              disabled={busy}
              onClick={() => setPendingPurge({ ids: all.map((entry) => entry.id), all: true })}
            >
              <Trash2 aria-hidden="true" className="h-4 w-4" />
              Dọn thùng rác
            </Button>
          </div>
        </div>
      )}

      {failure && <Alert>{failure}</Alert>}
      {renderBody()}

      {pendingPurge && (
        <ConfirmDialog
          title={pendingPurge.all ? "Dọn sạch thùng rác?" : `Xóa vĩnh viễn ${purgeCount} ${noun}?`}
          description={
            pendingPurge.all
              ? `Toàn bộ ${purgeCount} ${noun} trong thùng rác sẽ bị xóa hẳn cùng file ghi âm và nội dung liên quan. Không thể hoàn tác.`
              : `${purgeCount} ${noun} sẽ bị xóa hẳn cùng file ghi âm và nội dung liên quan. Không thể hoàn tác.`
          }
          confirmLabel="Xóa vĩnh viễn"
          isBusy={busy}
          onConfirm={() => void confirmPurge()}
          onCancel={() => setPendingPurge(null)}
        />
      )}
      {notice && <UndoToast message={notice} isUndoing={false} onDismiss={() => setNotice(null)} />}
    </div>
  );
}

interface TrashRowProps {
  entry: TrashEntry;
  icon: LucideIcon;
  now: Date;
  checked: boolean;
  busy: boolean;
  meta?: ReactNode;
  onToggle: () => void;
  onRestore: () => void;
  onPurge: () => void;
}

function TrashRow({ entry, icon: Icon, now, checked, busy, meta, onToggle, onRestore, onPurge }: TrashRowProps) {
  const left = daysRemaining(entry.purge_at, now);
  const urgent = left <= EXPIRING_SOON_DAYS;
  return (
    <li className={cn("flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3", checked && "bg-brand-light/50")}>
      <input
        type="checkbox"
        className={CHECKBOX_CLASS}
        checked={checked}
        onChange={onToggle}
        aria-label={`Chọn ${entry.title}`}
      />
      <span aria-hidden="true" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-surface text-ink-muted">
        <Icon className="h-4 w-4" />
      </span>
      <div className="min-w-0 flex-1 basis-48">
        <p title={entry.title} className="truncate text-sm font-medium text-ink">
          {entry.title}
        </p>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-ink-muted">
          <span>Đã xóa {new Date(entry.deleted_at).toLocaleDateString("vi-VN")}</span>
          <span className={cn("font-medium", urgent && "text-danger-ink")}>
            {left === 0 ? "Xóa hẳn hôm nay" : `Còn ${left} ngày`}
          </span>
          {meta}
        </p>
      </div>
      <div className="flex shrink-0 gap-2">
        <Button size="sm" disabled={busy} onClick={onRestore}>
          <RotateCcw aria-hidden="true" className="h-3.5 w-3.5" />
          Khôi phục
        </Button>
        <Button size="sm" variant="danger-outline" disabled={busy} onClick={onPurge}>
          Xóa vĩnh viễn
        </Button>
      </div>
    </li>
  );
}
