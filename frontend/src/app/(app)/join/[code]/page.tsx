import { JoinMeeting } from "@/components/meeting-centric/JoinMeeting";

/** Join a meeting from an invitation link. */
export default async function JoinCodePage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  return <JoinMeeting initialCode={code} />;
}
