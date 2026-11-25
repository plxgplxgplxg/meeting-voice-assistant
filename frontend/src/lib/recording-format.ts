export interface RecordingFormat {
  mimeType: string;
  extension: string;
}

const RECORDING_FORMATS: readonly RecordingFormat[] = [
  { mimeType: "audio/webm;codecs=opus", extension: "webm" },
  { mimeType: "audio/mp4", extension: "m4a" },
  { mimeType: "audio/ogg;codecs=opus", extension: "ogg" },
];

const EXTENSION_BY_CONTAINER: Readonly<Record<string, string>> = {
  "audio/webm": "webm",
  "audio/mp4": "m4a",
  "audio/ogg": "ogg",
};

/**
 * Pick the first recording format the browser can produce.
 *
 * Chrome and Firefox record WebM or Ogg while Safari only records MP4, so a fixed
 * `audio/webm` label would mislabel Safari files and fail server-side validation.
 *
 * @param isSupported - Capability probe, normally `MediaRecorder.isTypeSupported`.
 * @returns The preferred supported format, or null when none is supported.
 */
export function pickRecordingFormat(
  isSupported: (mimeType: string) => boolean
): RecordingFormat | null {
  return RECORDING_FORMATS.find((format) => isSupported(format.mimeType)) ?? null;
}

/**
 * Map the MIME type a recorder actually produced to an upload file extension.
 *
 * @param mimeType - `MediaRecorder.mimeType`, possibly with a codecs parameter.
 * @returns A backend-accepted extension, `webm` for unknown types.
 */
export function extensionForRecording(mimeType: string): string {
  const container = mimeType.split(";")[0].trim().toLowerCase();
  return EXTENSION_BY_CONTAINER[container] ?? "webm";
}
