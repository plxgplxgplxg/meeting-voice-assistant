"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { emptyTurn, reduceTurn, type LiveTurn } from "@/lib/assistant-events";
import { getErrorMessage, isApiError } from "@/lib/api/client";
import { localizeApiError } from "@/lib/error-messages";
import { queryKeys } from "@/lib/query-keys";
import type { AssistantEvent, ChatMessage } from "@/types/api";

const EMPTY_MESSAGES: ChatMessage[] = [];
const INTERRUPTED = "Kết nối bị gián đoạn. Thử lại để kiểm tra kết quả.";

interface PendingTurn<Extra> {
  id: string;
  message: string;
  extra?: Extra;
}

function loadPending<Extra>(key: string | undefined): PendingTurn<Extra> | null {
  if (!key) return null;
  try {
    const value = sessionStorage.getItem(key);
    return value ? JSON.parse(value) as PendingTurn<Extra> : null;
  } catch {
    return null;
  }
}

function storePending<Extra>(
  key: string | undefined, scope: string | undefined, pending: PendingTurn<Extra> | null
): void {
  if (!key) return;
  try {
    if (pending) {
      sessionStorage.setItem(key, JSON.stringify(pending));
      if (scope) sessionStorage.setItem(scope, key);
    } else {
      sessionStorage.removeItem(key);
      if (scope && sessionStorage.getItem(scope) === key) sessionStorage.removeItem(scope);
    }
  } catch {
    // A blocked browser store still allows retry within the mounted conversation.
  }
}

interface TurnStreamOptions<Extra> {
  /** Query key of the persisted messages; changing it switches to another conversation. */
  chatKey: QueryKey;
  /** Loads the persisted messages; the query stays disabled while this is null. */
  load: (() => Promise<ChatMessage[]>) | null;
  /** Streams one turn, calling ``onEvent`` for every event. */
  stream: (
    message: string,
    onEvent: (event: AssistantEvent) => void,
    signal: AbortSignal,
    turnId: string,
    extra?: Extra
  ) => Promise<void>;
  storageKey?: string;
  pendingScope?: string;
  /** Reacts to a streamed event, e.g. to refresh proposals. */
  onEvent?: (event: AssistantEvent) => void;
  /** Query keys to refresh once a turn has finished. */
  refreshAfterTurn?: QueryKey[];
}

/**
 * Find the interrupted conversation to reopen after a reload.
 * @param scope - Storage prefix scoped to the account and assistant surface.
 * @returns The conversation ID, or null for a new or implicit thread.
 */
export function pendingConversation(scope: string | undefined): string | null {
  if (!scope) return null;
  try {
    const key = sessionStorage.getItem(scope);
    if (!key?.startsWith(`${scope}:`) || !loadPending(key)) return null;
    const id = key.slice(scope.length + 1);
    return id === "latest" ? null : id;
  } catch {
    return null;
  }
}

/**
 * Persisted history plus the turn in progress of one assistant conversation.
 *
 * The meeting assistant and the workspace assistant differ only in how messages are loaded and
 * turns are streamed, so both are built on this hook. Mount it with a ``key`` per conversation so the
 * turn in progress never leaks into another one.
 *
 * @param options - Query key, loader, streamer and optional side effects.
 * @returns Messages, the live turn, ``send``, ``stop`` and error helpers.
 */
export function useTurnStream<Extra = undefined>({
  chatKey,
  load,
  stream,
  storageKey,
  pendingScope,
  onEvent: onStreamEvent,
  refreshAfterTurn = [],
}: TurnStreamOptions<Extra>) {
  const queryClient = useQueryClient();
  const [liveTurn, setLiveTurn] = useState<LiveTurn | null>(null);
  const controller = useRef<AbortController | null>(null);
  const [recovered, setRecovered] = useState(false);
  const [pending, setPending] = useState<PendingTurn<Extra> | null>(null);
  const refreshKeys = useRef(refreshAfterTurn);
  useEffect(() => { refreshKeys.current = refreshAfterTurn; }, [refreshAfterTurn]);

  const history = useQuery({
    queryKey: chatKey,
    queryFn: () => (load ? load() : Promise.resolve(EMPTY_MESSAGES)),
    enabled: load !== null,
  });

  useEffect(() => () => controller.current?.abort(), []);

  const execute = useCallback(async (request: PendingTurn<Extra>): Promise<void> => {
    if (controller.current) return;
    const abort = new AbortController();
    controller.current = abort;
    setPending(request);
    setRecovered(false);
    storePending(storageKey, pendingScope, request);
    setLiveTurn(emptyTurn(request.message));

    let complete = false;
    let restoredResult = false;
    let retryable = true;
    let errorText: string | null = null;
    const onEvent = (event: AssistantEvent): void => {
      if (event.type === "done") {
        complete = true;
        restoredResult = event.data.recovered === true;
      }
      if (event.type === "error") {
        errorText = localizeApiError(event.data.code, event.data.message);
      } else {
        setLiveTurn((turn) => turn && reduceTurn(turn, event));
      }
      onStreamEvent?.(event);
    };

    try {
      await stream(request.message, onEvent, abort.signal, request.id, request.extra);
    } catch (error) {
      if (!abort.signal.aborted) {
        retryable = !isApiError(error) || [0, 429, 503].includes(error.status) ||
          error.code === "TURN_IN_PROGRESS";
        errorText = getErrorMessage(error, INTERRUPTED);
      }
    } finally {
      if (complete || !retryable) storePending(storageKey, pendingScope, null);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: chatKey }),
        queryClient.invalidateQueries({ queryKey: queryKeys.conversationsAll }),
        ...refreshKeys.current.map((key) => queryClient.invalidateQueries({ queryKey: key })),
      ]);
      controller.current = null;
      if (!abort.signal.aborted) {
        if (complete || !retryable) setPending(null);
        if (complete) setRecovered(restoredResult);
        setLiveTurn((turn) => complete || !turn ? null : { ...turn, error: errorText ?? INTERRUPTED });
      }
    }
  }, [chatKey, onStreamEvent, pendingScope, queryClient, storageKey, stream]);

  const dismissError = (): void => {
    storePending(storageKey, pendingScope, null);
    setPending(null);
    setLiveTurn(null);
  };
  const restored = !liveTurn && !pending ? loadPending<Extra>(storageKey) : null;
  const retryable = pending ?? restored;
  const displayed = liveTurn ?? (restored && { ...emptyTurn(restored.message), error: INTERRUPTED });

  return {
    messages: history.data ?? EMPTY_MESSAGES,
    pendingTurnId: retryable?.id,
    recovered,
    isLoadingHistory: load !== null && history.isLoading,
    historyError: history.error,
    liveTurn: displayed,
    isStreaming: liveTurn !== null && liveTurn.error === null,
    send: (message: string, extra?: Extra): Promise<void> => execute({ id: crypto.randomUUID(), message, extra }),
    retry: retryable ? (): Promise<void> => execute(retryable) : undefined,
    stop: (): void => {
      controller.current?.abort();
      dismissError();
    },
    dismissError,
  };
}
