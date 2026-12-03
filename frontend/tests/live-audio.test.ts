import assert from "node:assert/strict";
import { test } from "node:test";
import { MAX_BUFFERED_FRAMES, PendingFrames, encodeFrame } from "../src/lib/live/frames.ts";
import { FrameCutter, PcmResampler, floatToInt16, rmsLevel } from "../src/lib/live/pcm.ts";

const ramp = (length: number, start = 0): Float32Array =>
  Float32Array.from({ length }, (_, i) => Math.sin((start + i) / 40));

test("resampling 48 kHz to 16 kHz yields a third of the samples", () => {
  const resampler = new PcmResampler(48000);
  const out = resampler.push(ramp(4800));
  assert.ok(Math.abs(out.length - 1600) <= 1, `got ${out.length}`);
});

test("resampling in small chunks matches resampling in one piece", () => {
  const whole = new PcmResampler(44100).push(ramp(8820));
  const chunked = new PcmResampler(44100);
  const pieces: number[] = [];
  for (let offset = 0; offset < 8820; offset += 128) {
    pieces.push(...Array.from(chunked.push(ramp(Math.min(128, 8820 - offset), offset))));
  }
  assert.ok(Math.abs(pieces.length - whole.length) <= 1);
  const common = Math.min(pieces.length, whole.length);
  for (let i = 0; i < common; i += 1) assert.ok(Math.abs(pieces[i] - whole[i]) <= 2, `sample ${i}`);
});

test("16 kHz input passes through unchanged apart from the lookahead sample", () => {
  const input = ramp(320);
  const out = new PcmResampler(16000).push(input);
  assert.equal(out.length, 319);
  assert.deepEqual(Array.from(out.slice(0, 5)), Array.from(floatToInt16(input.slice(0, 5))));
});

test("conversion clips and scales to the 16-bit range", () => {
  assert.deepEqual(Array.from(floatToInt16([0, 1, -1, 2, -2, 0.5])), [0, 32767, -32768, 32767, -32768, 16384]);
});

test("rms level is zero for silence and one for full-scale square waves", () => {
  assert.equal(rmsLevel(new Float32Array(100)), 0);
  assert.equal(rmsLevel(Float32Array.from({ length: 100 }, (_, i) => (i % 2 ? 1 : -1))), 1);
  assert.equal(rmsLevel(new Float32Array(0)), 0);
});

test("frame cutter releases fixed frames and keeps the remainder", () => {
  const cutter = new FrameCutter(4);
  assert.equal(cutter.push(Int16Array.from([1, 2, 3])).length, 0);
  const frames = cutter.push(Int16Array.from([4, 5, 6, 7, 8, 9]));
  assert.deepEqual(frames.map((f) => Array.from(f)), [[1, 2, 3, 4], [5, 6, 7, 8]]);
  assert.deepEqual(Array.from(cutter.flush() ?? []), [9]);
  assert.equal(cutter.flush(), null);
});

test("encoded frames carry a big-endian number and little-endian samples", () => {
  const bytes = new Uint8Array(encodeFrame(258, Int16Array.from([1, -2])));
  assert.deepEqual(Array.from(bytes), [0, 0, 1, 2, 1, 0, 254, 255]);
});

test("pending frames are resent from the requested number and removed when acknowledged", () => {
  const pending = new PendingFrames();
  for (let seq = 1; seq <= 6; seq += 1) pending.add(seq, encodeFrame(seq, Int16Array.from([seq])));
  pending.ack(3);
  assert.equal(pending.size, 3);
  assert.deepEqual(pending.from(5).map((b) => new DataView(b).getUint32(0)), [5, 6]);
  assert.deepEqual(pending.from(1).map((b) => new DataView(b).getUint32(0)), [4, 5, 6]);
});

test("the oldest frames are dropped beyond the buffer limit and counted", () => {
  const pending = new PendingFrames(3);
  for (let seq = 1; seq <= 5; seq += 1) pending.add(seq, new ArrayBuffer(8));
  assert.equal(pending.size, 3);
  assert.equal(pending.droppedCount, 2);
  assert.equal(MAX_BUFFERED_FRAMES, 6000);
});
