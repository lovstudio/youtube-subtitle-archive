export interface Line {
  t: number;
  ts: string;
  text: string;
}

export interface Video {
  id: string;
  rank: number;
  title: string;
  fullTitle: string;
  views: number;
  duration: number;
  upload: string;
  thumb: string;
  auto: boolean;
  wordCount: number;
  lines: Line[];
}

export interface FetchStatus {
  synced_at: string;
  discovered: number;
  fetched: number;
  pending: { id: string; title: string }[];
}

export interface Project {
  id: string;
  name: string;
  channel: string;
  synced_at?: string;
  videoCount?: number;
  discovered?: number;
  fetched?: number;
  pending?: { id: string; title: string }[];
}
