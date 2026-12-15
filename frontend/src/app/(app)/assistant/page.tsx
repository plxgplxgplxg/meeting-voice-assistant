import { WorkspaceAssistant } from "@/components/assistant/WorkspaceAssistant";

/** Open the workspace assistant on its own page. */
export default async function AssistantPage({ searchParams }: { searchParams: Promise<{ q?: string; meetings?: string; project?: string }> }) {
  const { q, meetings, project } = await searchParams;
  const ids = typeof meetings === "string" ? Array.from(new Set(meetings.split(",")
    .filter((value) => /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(value)))).slice(0, 50) : undefined;
  return <div className="h-[calc(100dvh-10rem)] min-h-[24rem] rounded-xl border border-line"><WorkspaceAssistant standalone key={meetings ?? project ?? "workspace"} meetingIds={ids} initialProject={typeof project === "string" ? project : undefined} initialQuestion={typeof q === "string" ? q.slice(0, 300) : undefined} /></div>;
}
