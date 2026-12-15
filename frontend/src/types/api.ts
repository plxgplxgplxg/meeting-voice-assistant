import type { MeetingStatus } from "@/lib/meeting-status";

export type SummaryStatus = "none" | "pending" | "ready" | "stale" | "failed";
export type IndexStatus = "none" | "pending" | "ready" | "stale" | "failed";
export type SharePermission = "viewer" | "editor";
export type MeetingPermission = "view" | "edit" | "manage";
export type ActionItemStatus = "pending" | "completed";
export type ChatRole = "user" | "assistant" | "tool";
export type ChatMessageStatus = "ok" | "error" | "cancelled";
export type ExportFormat = "docx" | "txt" | "srt" | "vtt" | "json";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  avatar_url: string | null;
  phone_number: string | null;
  bio: string | null;
  has_password: boolean;
  email_verified: boolean;
  is_active: boolean;
  created_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface RegisterResult {
  user: User;
  tokens: TokenPair;
  email_verification_required?: boolean;
  verification_code_sent?: boolean;
}

/** Answer of every endpoint that emails a one-time code. */
export interface OtpSendResult {
  expires_in: number;
  retry_after: number;
}

export type AccountOtpPurpose = "password_change" | "account_deletion";

export interface ChangePasswordResult {
  tokens: TokenPair;
}

export type ProgressStage = "queued" | "transcribing" | "finalizing";

/** Estimated progress of a meeting being processed; the speech provider reports no real percentage. */
export interface ProcessingProgress {
  percent: number;
  stage: ProgressStage;
}

export interface Meeting {
  id: string;
  title: string;
  status: MeetingStatus;
  duration_seconds: number;
  created_by: string | null;
  my_permission: MeetingPermission;
  can_use_agent_tools: boolean;
  progress?: ProcessingProgress | null;
  is_deleted: boolean;
  summary_status: SummaryStatus;
  index_status: IndexStatus;
  transcript_revision: number;
  failure_stage: string | null;
  failure_reason: string | null;
  phase?: "draft" | "scheduled" | "live" | "processing" | "ready" | "failed" | "cancelled";
  scheduled_start?: string | null;
  join_code?: string | null;
  project?: { id: string; name: string } | null;
  tags?: { id: string; name: string; label: string }[];
  participants?: import("@/lib/api/meeting-centric").Participant[];
  turns?: import("@/lib/api/meeting-centric").RecordingTurn[];
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

/** A meeting in the trash, restorable until ``purge_at``. */
export interface DeletedMeeting {
  id: string;
  title: string;
  status: MeetingStatus;
  duration_seconds: number;
  created_at: string;
  deleted_at: string;
  purge_at: string;
}

export interface MeetingBatchResult {
  affected: number;
}

export interface TranscriptSegmentUpdateResult extends TranscriptSegment {
  transcript_revision: number;
}

export interface RenameSpeakerResult {
  affected_segments: number;
  new_speaker_label: string;
  transcript_revision: number;
}

export interface DeleteSegmentsResult {
  deleted_segments: number;
  transcript_revision: number;
}

export interface MeetingShareLink {
  id: string;
  meeting_id: string;
  share_token: string;
  share_url: string;
  share_permission: SharePermission;
  expires_at: string | null;
}

export interface AudioUploadResult {
  meeting_id: string;
  audio_file_id: string;
  file_name: string;
  file_size_bytes: number;
  status: string;
}

export interface AudioStreamUrl {
  url: string;
  expires_at: number;
}

export interface TranscriptSegment {
  id: string;
  meeting_id: string;
  speaker_label: string;
  /** Stable identity of the voice; several speakers may share a ``speaker_label``. */
  speaker_id?: string;
  start_time: number;
  end_time: number;
  content: string;
  sequence_order: number;
  turn_id?: string | null;
  version?: number;
  created_at: string;
}

export interface Summary {
  id: string;
  meeting_id: string;
  executive_summary: string;
  key_points: (string | { text: string; segment_order?: number | null })[];
  decisions?: { text: string; segment_order?: number | null }[];
  chapters?: { title: string; start?: number | null; segment_order?: number | null }[];
  suggested_tags?: string[];
  created_at: string;
}

export interface ActionItem {
  id: string;
  meeting_id: string;
  description: string;
  assignee: string;
  status: ActionItemStatus;
  assignee_user_id?: string | null;
  review_state?: "suggested" | "approved" | "dismissed";
  links?: { id: string; provider: string; status: string; last_error?: string | null }[];
  due_date: string | null;
  created_at: string;
}

export interface Citation {
  segment_order?: number | null;
  label?: string | null;
  segment_id?: string;
  /** Set when the passage came from another recording than the one open (workspace answers). */
  meeting_id?: string;
  meeting_title?: string;
  speaker_label?: string;
  start_time: number;
  end_time?: number;
  quote?: string;
}

export interface ToolCall {
  name: string;
  args?: Record<string, unknown>;
}

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  citations: Citation[];
  tool_calls?: ToolCall[];
  status: ChatMessageStatus;
  /** False when an assistant answer cites no excerpt; null/undefined when not applicable. */
  grounded?: boolean | null;
  /** Cards the assistant cited, stored with the message. */
  blocks?: AssistantCard[];
  created_at: string;
}

export type ProjectRole = "owner" | "editor" | "viewer";
export type InviteRole = "editor" | "viewer";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  owner_id: string;
  my_role: string | null;
  members_count: number;
  meetings_count: number;
  created_at: string;
}

export interface ProjectMember {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  created_at: string;
}

export interface ProjectDetail {
  project: Project;
  my_role: string | null;
  members: ProjectMember[];
  meetings: Meeting[];
}

export interface CreateProjectPayload {
  name: string;
  description: string | null;
}

export interface Plan {
  id: string;
  slug: string;
  name: string;
  description: string | null;
  price_amount: number;
  currency: string;
  billing_interval: string;
  total_duration_limit_minutes: number;
  features: Record<string, unknown>;
  is_default: boolean;
  is_active: boolean;
}

export interface Subscription {
  id: string;
  plan_slug: string;
  plan_name: string;
  status: string;
  current_period_end: string;
  total_duration_limit_minutes: number;
  used_duration_minutes: number;
  remaining_duration_minutes: number;
}

export interface CheckoutDetails {
  order_id: string;
  order_code: string;
  amount: number;
  currency: string;
  bank_code: string;
  account_number: string;
  account_name: string;
  transfer_content: string;
  qr_url: string;
  expires_at: string;
  status: string;
}

export interface OrderStatus {
  order_code: string;
  status: string;
  paid_at: string | null;
}

export type AgentActionKind =
  | "transcript_ops"
  | "transcript_ops_batch"
  | "action_item_ops"
  | "summary_regenerate"
  | "task_create"
  | "task_send"
  | "agenda_set"
  | "tags_set"
  | "email_follow_up"
  | "email_remind"
  | "meeting_create";
export type AgentActionStatus =
  | "proposed"
  | "approved"
  | "rejected"
  | "applied"
  | "failed"
  | "expired";

export interface SegmentSnapshot {
  id: string;
  speaker_label: string;
  start_time: number;
  end_time: number;
  content: string;
  sequence_order: number;
}

export interface SegmentDiff {
  op: "update" | "delete" | "insert";
  segment_id: string;
  before: SegmentSnapshot | null;
  after: SegmentSnapshot | null;
  order_only: boolean;
}

export interface ActionItemDiff {
  op: "create" | "update" | "delete";
  action_item_id: string | null;
  before: Record<string, string | null> | null;
  after: Record<string, string | null> | null;
}

export interface AgentActionPreview {
  changes?: Array<SegmentDiff | ActionItemDiff>;
  summary?: string;
  base_revision?: number;
  operations?: number;
  segments_changed?: number;
  page_size?: number;
  pages?: number;
  unchecked_ranges?: Array<{ from_time: number; to_time: number; segments: number; normalize: boolean }>;
}

export interface AgentAction {
  id: string;
  conversation_id: string;
  meeting_id: string | null;
  kind: AgentActionKind;
  status: AgentActionStatus;
  base_revision: number;
  payload: Record<string, unknown>;
  preview: AgentActionPreview;
  result: Record<string, unknown> | null;
  change_set_id: string | null;
  created_at: string;
  decided_at: string | null;
}

export type TranscriptOperationPayload =
  | { op: "update_text"; segment_id: string; new_text: string }
  | { op: "reassign_speaker"; segment_ids: string[]; new_label: string }
  | { op: "delete_segments"; segment_ids: string[] };

export interface ApproveActionInput {
  operations?: TranscriptOperationPayload[];
  operation_indexes?: number[];
}

export interface ProposalPage {
  page: number;
  pages: number;
  total: number;
  changes: SegmentDiff[];
}

export interface AssistantUiContext {
  playing_segment_id?: string | null;
  playing_time?: number | null;
  selected_segment_ids?: string[];
  active_tab?: "transcript" | "summary" | "tasks" | "documents" | "chat";
}

export interface ChangeSetSummary {
  id: string;
  revision: number;
  actor_type: "user" | "agent" | "system";
  actor_user_id: string | null;
  summary: string;
  reverts_change_set_id: string | null;
  reverted: boolean;
  created_at: string;
}

export interface ChangeSetDetail extends ChangeSetSummary {
  operations: Array<Record<string, unknown>>;
  changes: SegmentDiff[];
}

export interface ChangeSetResult {
  change_set_id: string;
  revision: number;
  affected_segment_ids: string[];
}

export type ArtifactKind =
  | "minutes_docx"
  | "minutes_txt"
  | "email_draft"
  | "srt"
  | "vtt"
  | "json_export"
  | "custom_md";

export interface MeetingArtifact {
  id: string;
  meeting_id: string;
  kind: ArtifactKind;
  title: string;
  mime_type: string;
  size_bytes: number;
  source_revision: number;
  created_at: string;
}

export type AssistantEvent =
  | { type: "token"; data: { text: string } }
  | { type: "tool_start"; data: { name: string; args?: Record<string, unknown> } }
  | { type: "tool_end"; data: { name: string; summary?: string } }
  | { type: "proposal"; data: AgentAction }
  | { type: "citation"; data: Citation }
  | { type: "card"; data: AssistantCard }
  | { type: "done"; data: { message_id: string; grounded?: boolean | null; recovered?: boolean } }
  | { type: "error"; data: { code: string; message: string } };

export interface LiveSession {
  meeting_id: string;
  session_id: string;
  title: string;
  status: "active" | "interrupted" | "finalized" | "abandoned";
  audio_seconds: number;
  last_seq: number;
  created_at: string;
  last_seen_at: string;
}

export interface LiveFinalizeResult {
  meeting_id: string;
  status: MeetingStatus;
  audio_file_id: string | null;
  discarded: boolean;
}

export interface DraftSegment {
  id: string;
  sequence_order: number;
  start_time: number;
  end_time: number;
  content: string;
}

export interface AuthSession {
  id: string;
  device_name: string | null;
  browser: string | null;
  os: string | null;
  ip_address: string | null;
  login_method: string;
  created_at: string;
  last_active_at: string;
  is_current: boolean;
}

export interface LoginHistoryEntry {
  id: string;
  status: "success" | "failed";
  failure_reason: string | null;
  method: string;
  device_name: string | null;
  browser: string | null;
  os: string | null;
  ip_address: string | null;
  created_at: string;
}

export interface DeleteAccountPreview {
  owned_projects: number;
  owned_projects_with_members: number;
  has_password: boolean;
  can_delete: boolean;
}

export interface ProfileUpdate {
  full_name?: string;
  phone_number?: string | null;
  bio?: string | null;
}

export interface ProjectInvitation {
  id: string;
  email: string;
  role: string;
  status: string;
  expires_at: string;
  created_at: string;
}

export interface ProjectInviteOutcome {
  added_member: ProjectMember | null;
  invitation: ProjectInvitation | null;
}

export interface ProjectInviteLink {
  enabled: boolean;
  role: InviteRole;
  token: string | null;
}

export interface JoinedProject {
  project_id: string;
  name: string;
  role: string;
}

export interface ProjectActivity {
  id: string;
  action: string;
  actor_id: string | null;
  actor_name: string | null;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface DeletedProject {
  id: string;
  name: string;
  deleted_at: string;
  purge_at: string;
}

export interface ProjectActionItem {
  id: string;
  meeting_id: string;
  description: string;
  assignee: string;
  status: string;
  due_date: string | null;
  source: string;
  created_at: string;
}

/** A recording the assistant pointed at, shown as a card that opens it. */
export interface MeetingCardData {
  type: "meeting";
  label: string;
  meeting_id: string;
  title: string;
  meeting_date: string;
  category?: string | null;
  category_label?: string | null;
  summary_snippet?: string;
  project_names?: string[];
  processing?: boolean;
  is_deleted?: boolean;
  deleted_at?: string | null;
}

/** An action item the assistant pointed at, shown as a card that opens its recording. */
export interface TaskCardData {
  type: "task";
  label: string;
  task_id: string;
  meeting_id: string;
  meeting_title: string;
  meeting_date: string;
  description: string;
  assignee: string;
  status: string;
  due_date?: string | null;
  overdue?: boolean;
}

export type AssistantCard = MeetingCardData | TaskCardData;

export type ConversationScope = "meeting" | "workspace" | "meeting_set" | "live_meeting";

export interface Conversation {
  id: string;
  scope: ConversationScope;
  title: string | null;
  meeting: { id: string; title: string } | null;
  project_id: string | null;
  project_name: string | null;
  message_count: number;
  created_at: string;
  last_message_at: string;
}

export interface DocumentTemplate {
  id: string;
  title: string;
  description: string;
  format: string;
  locked: boolean;
  existing_artifact_id: string | null;
}
