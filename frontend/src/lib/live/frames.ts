export const SEQ_BYTES = 4;
export const MAX_BUFFERED_FRAMES = 6000;

/**
 * Wire format of one audio frame: a 4-byte big-endian frame number followed by 16-bit PCM
 * in little-endian byte order.
 *
 * @param seq - Frame number, starting at 1.
 * @param pcm - 16 kHz mono samples.
 * @returns The bytes to send over the WebSocket.
 */
export function encodeFrame(seq: number, pcm: Int16Array): ArrayBuffer {
  const buffer = new ArrayBuffer(SEQ_BYTES + pcm.length * 2);
  const view = new DataView(buffer);
  view.setUint32(0, seq, false);
  for (let i = 0; i < pcm.length; i += 1) view.setInt16(SEQ_BYTES + i * 2, pcm[i], true);
  return buffer;
}

/**
 * Frames sent but not yet acknowledged by the server, kept so they can be resent after a
 * reconnect. The oldest frames are dropped beyond the limit (about ten minutes of audio).
 */
export class PendingFrames {
  private frames = new Map<number, ArrayBuffer>();
  private dropped = 0;
  private readonly limit: number;

  /**
   * @param limit - Maximum number of frames kept.
   */
  constructor(limit: number = MAX_BUFFERED_FRAMES) {
    this.limit = limit;
  }

  /**
   * Remember a frame until it is acknowledged.
   *
   * @param seq - Frame number.
   * @param data - Encoded frame.
   */
  add(seq: number, data: ArrayBuffer): void {
    this.frames.set(seq, data);
    while (this.frames.size > this.limit) {
      const oldest = Array.from(this.frames.keys())[0];
      this.frames.delete(oldest);
      this.dropped += 1;
    }
  }

  /**
   * Forget every frame up to and including ``seq``.
   *
   * @param seq - Highest frame number the server has stored.
   */
  ack(seq: number): void {
    for (const key of Array.from(this.frames.keys())) {
      if (key <= seq) this.frames.delete(key);
    }
  }

  /**
   * Frames from ``seq`` on, oldest first, for resending.
   *
   * @param seq - First frame number the server wants.
   * @returns The kept frames with a number of at least ``seq``.
   */
  from(seq: number): ArrayBuffer[] {
    return Array.from(this.frames.entries()).filter(([key]) => key >= seq).sort((a, b) => a[0] - b[0]).map(([, data]) => data);
  }

  /** Number of frames waiting for an acknowledgement. */
  get size(): number {
    return this.frames.size;
  }

  /** Number of frames discarded because the buffer was full (audio the server never received). */
  get droppedCount(): number {
    return this.dropped;
  }
}
