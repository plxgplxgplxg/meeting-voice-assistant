"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { emptyTurn, reduceTurn, type LiveTurn } from "@/lib/assistant-events";
import { getErrorMessage } from "@/lib/api";
import { queryKeys } from "@/lib/query-keys";
import type { AssistantEvent, ChatMessage } from "@/types/api";

const EMPTY_MESSAGES: ChatMessage[] = [];
const ASK_FAILED_MESSAGE = "Không thể liên hệ trợ lý lúc này. Vui lòng thử lại sau.";

interface TurnStreamOptions<Extra> {
  /** Query key of the persisted messages; changing it switches to another conversation. */
  chatKey: QueryKey;
  /** Loads the persisted messages; the query stays disabled while this is null. */
  load: (() => Promise<ChatMessage[]>) | null;
  /** Streams one turn, calling ``onEvent`` for every event. */
  stream: (message: string, onEvent: (event: AssistantEvent) => void, signal: AbortSignal, extra?: Extra) => Promise<void>;
  /** Reacts to a streamed event, e.g. to refresh proposals. */
  onEvent?: (event: AssistantEvent) => void;
  /** Query keys to refresh once a turn has finished. */
  refreshAfterTurn?: QueryKey[];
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
  onEvent: onStreamEvent,
  refreshAfterTurn = [],
}: TurnStreamOptions<Extra>) {
  const queryClient = useQueryClient();
  const [liveTurn, setLiveTurn] = useState<LiveTurn | null>(null);
  const controller = useRef<AbortController | null>(null);

  const history = useQuery({
    queryKey: chatKey,
    queryFn: () => (load ? load() : Promise.resolve(EMPTY_MESSAGES)),
    enabled: load !== null,
  });

  useEffect(() => () => controller.current?.abort(), []);

  const send = useCallback(
    async (message: string, extra?: Extra): Promise<void> => {
      const abort = new AbortController();
      controller.current = abort;
      setLiveTurn(emptyTurn(message));

      const onEvent = (event: AssistantEvent): void => {
        setLiveTurn((turn) => (turn ? reduceTurn(turn, event) : turn));
        onStreamEvent?.(event);
      };

      try {
        await stream(message, onEvent, abort.signal, extra);
      } catch (error) {
        if (!abort.signal.aborted) {
          const text = getErrorMessage(error, ASK_FAILED_MESSAGE);
          setLiveTurn((turn) => (turn ? { ...turn, error: text } : turn));
        }
      }

      await queryClient.invalidateQueries({ queryKey: chatKey });
      await queryClient.invalidateQueries({ queryKey: queryKeys.conversationsAll });
      for (const key of refreshAfterTurn) await queryClient.invalidateQueries({ queryKey: key });
      if (abort.signal.aborted) {
        setLiveTurn(null);
        return;
      }
      setLiveTurn((turn) => (turn?.error ? turn : null));
    },
    // refreshAfterTurn is rebuilt every render by callers; its content is stable per conversation.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [chatKey, queryClient, stream, onStreamEvent]
  );

  const stop = useCallback((): void => controller.current?.abort(), []);

  return {
    messages: history.data ?? EMPTY_MESSAGES,
    isLoadingHistory: load !== null && history.isLoading,
    historyError: history.error,
    liveTurn,
    isStreaming: liveTurn !== null && liveTurn.error === null,
    send,
    stop,
    dismissError: () => setLiveTurn(null),
  };
}
