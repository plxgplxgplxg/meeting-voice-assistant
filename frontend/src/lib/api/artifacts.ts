import type { DocumentTemplate, MeetingArtifact } from "@/types/api";
import { downloadFile, fetchApi } from "./client";

/**
 * List the generated documents of a meeting.
 *
 * @param meetingId - Meeting identifier.
 * @returns Artifacts, newest first.
 */
export function listArtifacts(meetingId: string): Promise<MeetingArtifact[]> {
  return fetchApi<MeetingArtifact[]>(`/meetings/${meetingId}/artifacts`);
}

/**
 * Delete a generated document (creator only).
 *
 * @param meetingId - Meeting identifier.
 * @param artifactId - Artifact identifier.
 */
export async function deleteArtifact(
  meetingId: string,
  artifactId: string
): Promise<void> {
  await fetchApi(`/meetings/${meetingId}/artifacts/${artifactId}`, { method: "DELETE" });
}

/**
 * Download a generated document.
 *
 * @param meetingId - Meeting identifier.
 * @param artifact - Artifact to download.
 */
export function downloadArtifact(
  meetingId: string,
  artifact: MeetingArtifact
): Promise<void> {
  return downloadFile(
    `/meetings/${meetingId}/artifacts/${artifact.id}/download`,
    artifact.title
  );
}

/**
 * List the built-in document templates of a meeting.
 *
 * @param meetingId - Meeting identifier.
 * @returns Templates; the locked ones need a paid plan on the meeting owner.
 */
export function listDocumentTemplates(meetingId: string): Promise<DocumentTemplate[]> {
  return fetchApi<DocumentTemplate[]>(`/meetings/${meetingId}/document-templates`);
}

/**
 * Generate a document from a template, or get the earlier file when the content is unchanged.
 *
 * @param meetingId - Meeting identifier.
 * @param templateId - Template identifier.
 * @returns The stored document.
 */
export function generateFromTemplate(meetingId: string, templateId: string): Promise<MeetingArtifact> {
  return fetchApi<MeetingArtifact>(`/meetings/${meetingId}/document-templates/${templateId}`, {
    method: "POST",
  });
}
