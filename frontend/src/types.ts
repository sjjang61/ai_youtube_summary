export type SummaryStatus = "pending" | "processing" | "completed" | "failed";

// ── 관심 채널 ────────────────────────────────────────────────────────────────

export interface Channel {
  id: number;
  channel_id: string;
  url: string;
  name: string | null;
  thumbnail: string | null;
  check_interval_minutes: number;
  next_check_at: string | null;
  last_checked_at: string | null;
  collect_since: string | null;
  is_active: boolean;
  created_at: string;
}

export interface ChannelCreateRequest {
  url: string;
  check_interval_minutes: number;
  start_at: string; // ISO 8601
  collect_since: string | null; // ISO 8601, null = 제한 없음
}

export interface ChannelUpdateRequest {
  check_interval_minutes?: number;
  is_active?: boolean;
  collect_since?: string | null;
  clear_collect_since?: boolean;
}

export interface Storyboard {
  sprites: string[];
  rows: number;
  cols: number;
  width: number;
  height: number;
  interval: number;
}

export interface VideoInfo {
  video_id: string;
  title: string | null;
  channel: string | null;
  thumbnail: string | null;
  duration: number | null;
  created_at: string;
  storyboard: Storyboard | null;
}

export interface Scene {
  id: number;
  start_seconds: number;
  timestamp_label: string | null;
  title: string | null;
  summary: string | null;
  key_quote: string | null;
}

export interface SummaryCreateResponse {
  summary_id: number;
  video_id: string;
  status: SummaryStatus;
  message: string;
}

export interface SummaryDetailResponse {
  summary_id: number;
  status: SummaryStatus;
  video: VideoInfo | null;
  overall_summary: string | null;
  report_summary: string | null;
  scenes: Scene[];
  error_message: string | null;
}

export interface SummaryListItem {
  summary_id: number;
  video_id: string;
  title: string | null;
  channel: string | null;
  thumbnail: string | null;
  overall_summary: string | null;
  created_at: string;
}

export interface SummaryListResponse {
  total: number;
  page: number;
  size: number;
  items: SummaryListItem[];
}
