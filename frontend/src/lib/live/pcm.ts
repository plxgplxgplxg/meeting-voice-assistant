export const TARGET_SAMPLE_RATE = 16000;
export const FRAME_SAMPLES = 1600;

/**
 * Converts microphone audio of any sample rate to 16 kHz mono signed 16-bit PCM.
 *
 * Input arrives in arbitrary chunk sizes (an AudioWorklet delivers 128 samples at a time). The
 * resampler keeps the fractional read position between chunks so no samples are repeated or lost.
 */
export class PcmResampler {
  private readonly ratio: number;
  private position = 0;
  private carry = 0;
  private hasCarry = false;

  /**
   * @param inputRate - Sample rate of the incoming audio, in Hz.
   * @param outputRate - Sample rate to produce, in Hz.
   */
  constructor(inputRate: number, outputRate: number = TARGET_SAMPLE_RATE) {
    if (inputRate <= 0 || outputRate <= 0) throw new Error("Sample rates must be positive.");
    this.ratio = inputRate / outputRate;
  }

  private withCarry(input: Float32Array): Float32Array {
    const merged = new Float32Array(input.length + 1);
    merged[0] = this.carry;
    merged.set(input, 1);
    return merged;
  }

  /**
   * Resample one chunk.
   *
   * @param input - Mono samples in the range -1 to 1.
   * @returns Output samples as signed 16-bit PCM (may be empty for a very short chunk).
   */
  push(input: Float32Array): Int16Array {
    const samples = this.hasCarry ? this.withCarry(input) : input;
    const out: number[] = [];
    while (this.position + 1 < samples.length) {
      const index = Math.floor(this.position);
      const fraction = this.position - index;
      out.push(samples[index] * (1 - fraction) + samples[index + 1] * fraction);
      this.position += this.ratio;
    }
    const consumed = Math.min(Math.floor(this.position), samples.length - 1);
    this.carry = samples[consumed] ?? 0;
    this.hasCarry = samples.length > 0;
    this.position -= consumed;
    return floatToInt16(out);
  }
}

/**
 * Convert float samples to little-endian signed 16-bit range, clipping out-of-range values.
 *
 * @param samples - Values nominally in -1..1.
 * @returns The converted samples.
 */
export function floatToInt16(samples: ArrayLike<number>): Int16Array {
  const out = new Int16Array(samples.length);
  for (let i = 0; i < samples.length; i += 1) {
    const clipped = Math.max(-1, Math.min(1, samples[i]));
    out[i] = clipped < 0 ? Math.round(clipped * 0x8000) : Math.round(clipped * 0x7fff);
  }
  return out;
}

/**
 * Root-mean-square level of float samples, for the microphone meter.
 *
 * @param samples - Mono samples in -1..1.
 * @returns A value between 0 (silence) and 1 (full scale).
 */
export function rmsLevel(samples: Float32Array): number {
  if (samples.length === 0) return 0;
  let sum = 0;
  for (let i = 0; i < samples.length; i += 1) sum += samples[i] * samples[i];
  return Math.sqrt(sum / samples.length);
}

/**
 * Collects PCM samples and releases them in fixed-size frames.
 */
export class FrameCutter {
  private pending: Int16Array = new Int16Array(0);
  private readonly frameSamples: number;

  /**
   * @param frameSamples - Samples per frame (1600 is 100 ms at 16 kHz).
   */
  constructor(frameSamples: number = FRAME_SAMPLES) {
    this.frameSamples = frameSamples;
  }

  /**
   * Add samples and take every complete frame.
   *
   * @param samples - New PCM samples.
   * @returns Complete frames, oldest first; the remainder stays buffered.
   */
  push(samples: Int16Array): Int16Array[] {
    const merged = new Int16Array(this.pending.length + samples.length);
    merged.set(this.pending);
    merged.set(samples, this.pending.length);
    const frames: Int16Array[] = [];
    let offset = 0;
    while (merged.length - offset >= this.frameSamples) {
      frames.push(merged.slice(offset, offset + this.frameSamples));
      offset += this.frameSamples;
    }
    this.pending = merged.slice(offset);
    return frames;
  }

  /**
   * Take whatever is buffered as a final short frame.
   *
   * @returns The partial frame, or null when nothing is buffered.
   */
  flush(): Int16Array | null {
    if (this.pending.length === 0) return null;
    const rest = this.pending;
    this.pending = new Int16Array(0);
    return rest;
  }
}
