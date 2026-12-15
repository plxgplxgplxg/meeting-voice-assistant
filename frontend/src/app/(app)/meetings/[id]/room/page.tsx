import { MeetingRoom } from "@/components/meeting-centric/MeetingRoom";

/** Open the real-time meeting room. */
export default async function RoomPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <MeetingRoom meetingId={id} />;
}
