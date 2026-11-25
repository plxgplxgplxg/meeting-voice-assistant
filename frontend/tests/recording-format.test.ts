import assert from "node:assert/strict";
import { test } from "node:test";
import {
  extensionForRecording,
  pickRecordingFormat,
} from "../src/lib/recording-format.ts";

test("Chrome and Firefox style support picks WebM first", () => {
  const format = pickRecordingFormat(() => true);
  assert.deepEqual(format, { mimeType: "audio/webm;codecs=opus", extension: "webm" });
});

test("Safari only supports MP4 so the recording is not labelled WebM", () => {
  const format = pickRecordingFormat((mime) => mime === "audio/mp4");
  assert.deepEqual(format, { mimeType: "audio/mp4", extension: "m4a" });
});

test("no supported format yields null so the recorder can fall back to the default", () => {
  assert.equal(pickRecordingFormat(() => false), null);
});

test("the extension follows the container the recorder produced", () => {
  assert.equal(extensionForRecording("audio/webm;codecs=opus"), "webm");
  assert.equal(extensionForRecording("audio/mp4"), "m4a");
  assert.equal(extensionForRecording("AUDIO/OGG; codecs=opus"), "ogg");
  assert.equal(extensionForRecording(""), "webm");
});
