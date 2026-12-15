import type { FrameStore } from "./frame-store";
import { PendingFrames, encodeFrame } from "./frames";

export type SocketState = "connecting" | "live" | "reconnecting" | "closed";

export interface LiveSocketHandlers {
  onState: (state: SocketState) => void;
  onPartial: (text: string) => void;
  onFinal: (text: string, start: number, end: number) => void;
  onDraftUnavailable: () => void;
  onQuota: (event: { kind: "warning" | "exhausted"; remainingSeconds: number }) => void;
  onError: (code: string, message: string) => void;
  onFinished: (audioSeconds: number) => void;
}

interface ServerMessage {
  type: string;
  next_seq?: number;
  seq?: number;
  text?: string;
  start?: number;
  end?: number;
  code?: string;
  message?: string;
  remaining_seconds?: number;
  audio_seconds?: number;
}

const RETRY_DELAYS_MS = [500, 1000, 2000, 4000, 8000];
const FATAL_CODES = new Set(["LIVE_SESSION_CLOSED", "NOT_FOUND", "PERMISSION_DENIED", "INVALID_TOKEN", "ACCOUNT_DISABLED", "NOT_YOUR_TURN"]);

/**
 * WebSocket to the live recording endpoint with numbered audio frames.
 *
 * Frames stay in a buffer until the server acknowledges them, so after a dropped connection the
 * socket reconnects, learns the next frame number the server needs and resends from there. The
 * buffer holds about ten minutes of audio; beyond that the oldest frames are lost.
 */
export class LiveSocket {
  private socket: WebSocket | null = null;
  private readonly pending = new PendingFrames();
  private seq = 0;
  private attempts = 0;
  private closedByUser = false;
  private networkAvailable = true;
  private finishing = false;
  private ready = false;
  private reportedStorageFailure = false;
  private retryTimer: ReturnType<typeof setTimeout> | null = null;
  private readonly url: string;
  private readonly tokenProvider: () => Promise<string | null>;
  private readonly handlers: LiveSocketHandlers;

  /**
   * @param url - ``ws(s)://`` address of ``/api/v1/meetings/{id}/live``.
   * @param tokenProvider - Returns a fresh access token before every (re)connect.
   * @param handlers - Callbacks for connection state and server messages.
   */
  constructor(
    url: string, tokenProvider: () => Promise<string | null>, handlers: LiveSocketHandlers,
    private readonly storage?: FrameStore,
  ) {
    this.url = url;
    this.tokenProvider = tokenProvider;
    this.handlers = handlers;
  }

  /** Restore contiguous frames after the last one acknowledged by the server. */
  async restore(lastAcknowledged: number): Promise<void> {
    this.continueAfter(lastAcknowledged);
    if (!this.storage) return;
    try {
      for (const frame of await this.storage.read()) {
        const sequence = frame.key[1];
        if (sequence <= this.seq) continue;
        if (sequence !== this.seq + 1) break;
        this.pending.add(sequence, frame.bytes);
        this.seq = sequence;
      }
    } catch {
      this.storageFailed();
    }
  }

  private storageFailed(): void {
    if (this.reportedStorageFailure) return;
    this.reportedStorageFailure = true;
    this.handlers.onError("OFFLINE_STORAGE_UNAVAILABLE", "Không lưu được bộ đệm ghi âm trên thiết bị.");
  }

  private acknowledge(sequence: number): void {
    this.pending.ack(sequence);
    void this.storage?.acknowledge(sequence).catch(() => this.storageFailed());
  }

  /** Open the connection; resolves after the first attempt has been started. */
  async connect(): Promise<void> {
    if (this.closedByUser || !this.networkAvailable) return;
    this.handlers.onState(this.attempts === 0 ? "connecting" : "reconnecting");
    const token = await this.tokenProvider();
    if (this.closedByUser || !this.networkAvailable) return;
    if (!token) {
      this.handlers.onError("INVALID_TOKEN", "Phiên đăng nhập đã hết hạn.");
      return;
    }
    const socket = new WebSocket(this.url);
    this.socket = socket;
    socket.binaryType = "arraybuffer";
    socket.onopen = () => socket.send(JSON.stringify({ token }));
    socket.onmessage = (event) => this.onMessage(event.data as string);
    socket.onclose = (event) => this.onClose(socket, event.code);
  }

  /**
   * Queue and send one frame of 16 kHz mono PCM.
   *
   * @param pcm - Samples of the frame.
   */
  sendAudio(pcm: Int16Array): void {
    this.seq += 1;
    const data = encodeFrame(this.seq, pcm);
    this.pending.add(this.seq, data);
    void this.storage?.write(this.seq, data).catch(() => this.storageFailed());
    if (this.socket?.readyState === WebSocket.OPEN && this.ready) this.socket.send(data);
  }

  /** Pause the network connection while capture continues and resume from the server cursor. */
  setNetworkAvailable(available: boolean): void {
    if (this.closedByUser || this.networkAvailable === available) return;
    this.networkAvailable = available;
    if (available) {
      this.attempts = Math.max(this.attempts, 1);
      void this.connect();
      return;
    }
    if (this.retryTimer) clearTimeout(this.retryTimer);
    this.ready = false;
    const previous = this.socket;
    this.socket = null;
    previous?.close();
    this.handlers.onState("reconnecting");
  }

  /** Ask the server to flush and finish; ``onFinished`` fires when it has. */
  finish(): void {
    this.finishing = true;
    if (this.socket?.readyState === WebSocket.OPEN) this.socket.send(JSON.stringify({ type: "finish" }));
  }

  /** Close without finishing; the server keeps the audio and marks the session interrupted. */
  close(): void {
    this.closedByUser = true;
    if (this.retryTimer) clearTimeout(this.retryTimer);
    this.socket?.close();
    this.handlers.onState("closed");
  }

  /** Frames not yet acknowledged by the server. */
  get unsentFrames(): number {
    return this.pending.size;
  }

  /** Frames lost because the buffer overflowed while offline. */
  get lostFrames(): number {
    return this.pending.droppedCount;
  }

  /** Number of the last frame produced; the next recording continues after it. */
  get lastSeq(): number {
    return this.seq;
  }

  /**
   * Continue numbering after frames the server already stored (resuming an interrupted recording).
   *
   * @param seq - Highest frame number stored on the server.
   */
  continueAfter(seq: number): void {
    this.seq = Math.max(this.seq, seq);
  }

  private onMessage(raw: string): void {
    let message: ServerMessage;
    try {
      message = JSON.parse(raw) as ServerMessage;
    } catch {
      return;
    }
    switch (message.type) {
      case "ready": {
        this.attempts = 0;
        this.ready = true;
        const next = message.next_seq ?? 1;
        if (this.seq < next - 1) this.seq = next - 1;
        this.acknowledge(next - 1);
        this.pending.from(next).forEach((frame) => this.socket?.send(frame));
        if (this.finishing) this.socket?.send(JSON.stringify({ type: "finish" }));
        this.handlers.onState("live");
        break;
      }
      case "ack":
        this.acknowledge(message.seq ?? 0);
        break;
      case "resync":
        this.pending.from(message.next_seq ?? 1).forEach((frame) => this.socket?.send(frame));
        break;
      case "partial":
        this.handlers.onPartial(message.text ?? "");
        break;
      case "final":
        this.handlers.onFinal(message.text ?? "", message.start ?? 0, message.end ?? 0);
        break;
      case "draft_unavailable":
        this.handlers.onDraftUnavailable();
        break;
      case "quota_warning":
        this.handlers.onQuota({ kind: "warning", remainingSeconds: message.remaining_seconds ?? 0 });
        break;
      case "quota_exhausted":
        this.handlers.onQuota({ kind: "exhausted", remainingSeconds: 0 });
        break;
      case "finished":
        this.finishing = false;
        this.closedByUser = true;
        this.handlers.onFinished(message.audio_seconds ?? 0);
        break;
      case "error":
        if (FATAL_CODES.has(message.code ?? "")) this.closedByUser = true;
        this.handlers.onError(message.code ?? "LIVE_ERROR", message.message ?? "");
        break;
      default:
        break;
    }
  }

  private onClose(socket: WebSocket, code: number): void {
    if (socket !== this.socket) return;
    if (code === 4410 || code === 4403 || code === 4409) {
      this.closedByUser = true;
      this.handlers.onError(code === 4410 ? "TURN_PASSED" : "NOT_YOUR_TURN", "");
    }
    this.ready = false;
    if (this.closedByUser) {
      this.handlers.onState("closed");
      return;
    }
    const delay = RETRY_DELAYS_MS[Math.min(this.attempts, RETRY_DELAYS_MS.length - 1)];
    this.attempts += 1;
    this.handlers.onState("reconnecting");
    this.retryTimer = setTimeout(() => void this.connect(), delay);
  }
}
