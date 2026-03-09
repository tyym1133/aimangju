const API_BASE = "/api";

export interface Hotspot {
  id: string;
  title: string;
  source: string;
  score: number;
  heat_index: number;
  content_score: number | null;
  created_at: string;
}

export interface Project {
  id: string;
  hotspot_id: string;
  status: string;
  error_message: string | null;
  variant_group: string | null;
  video_config: VideoConfig | null;
  created_at: string;
  updated_at: string;
}

export interface VideoConfig {
  model_name?: string;
  mode?: string;
  duration?: number;
  aspect_ratio?: string;
}

export interface Script {
  id: string;
  project_id: string;
  version: number;
  title: string;
  characters: { id: string; name: string; appearance: string; personality: string }[];
  frames: {
    frame_id: number;
    scene_description: string;
    character_ids: string[];
    dialogue: string;
    emotion: string;
    camera_angle: string;
    duration: number;
  }[];
  style: string | null;
  bgm_mood: string | null;
  created_at: string;
}

export interface PublishRecord {
  id: string;
  project_id: string;
  platform: string;
  publish_url: string | null;
  status: string;
  published_at: string | null;
}

export interface VideoSegment {
  id: string;
  project_id: string;
  frame_index: number;
  generator_name: string;
  external_task_id: string | null;
  status: string;
  video_url: string | null;
  created_at: string;
}

export interface FinalVideo {
  id: string;
  project_id: string;
  video_url: string;
  duration_seconds: number | null;
  resolution: string | null;
  created_at: string;
}

export interface ProjectDetail extends Project {
  hotspot_title: string | null;
  scripts: Script[];
  video_segments: VideoSegment[];
  final_videos: FinalVideo[];
  publish_records: PublishRecord[];
}

export interface KeyInfo {
  label: string;
  value: string;
  configured: boolean;
}

export interface TestResult {
  success: boolean;
  detail?: string;
  error?: string;
}

export interface DashboardStats {
  hotspot_count: number;
  project_status: Record<string, number>;
  publish_counts: Record<string, number>;
  total_projects: number;
  total_published: number;
}

export interface PerformanceRecord {
  id: string;
  project_id: string;
  platform: string;
  title: string;
  publish_url: string | null;
  published_at: string | null;
  stats: Record<string, number>;
}

export interface PerformanceData {
  records: PerformanceRecord[];
  totals: Record<string, number>;
}

export interface InsightEntry {
  value: string;
  sample_count: number;
  avg_views: number;
  avg_likes: number;
  avg_comments: number;
  avg_shares: number;
  effectiveness_score: number;
}

export interface ABTestResult {
  group_id: string;
  variants: {
    project_id: string;
    status: string;
    title: string | null;
    style: string | null;
    publish_count: number;
    stats: Record<string, number>;
  }[];
}

async function fetchJSON<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  listHotspots: (limit = 20) => fetchJSON<Hotspot[]>(`/hotspots/?limit=${limit}`),
  triggerCrawl: () => fetchJSON<{ status: string }>("/hotspots/crawl", { method: "POST" }),
  listProjects: () => fetchJSON<Project[]>("/projects/"),
  getProject: (id: string) => fetchJSON<ProjectDetail>(`/projects/${id}`),
  advanceProject: (id: string) =>
    fetchJSON<{ status: string }>(`/projects/${id}/advance`, { method: "POST" }),
  retryProject: (id: string) =>
    fetchJSON<{ status: string }>(`/projects/${id}/retry`, { method: "POST" }),
  getProjectLogs: (id: string, since = 0) =>
    fetchJSON<{ logs: string[]; next: number }>(`/projects/${id}/logs?since=${since}`),
  updateVideoConfig: (id: string, config: VideoConfig) =>
    fetchJSON<{ video_config: VideoConfig }>(`/projects/${id}/video-config`, {
      method: "PUT",
      body: JSON.stringify(config),
    }),
  createProject: (hotspotId: string) =>
    fetchJSON<Project>("/projects/", {
      method: "POST",
      body: JSON.stringify({ hotspot_id: hotspotId }),
    }),
  getScripts: (projectId: string) => fetchJSON<Script[]>(`/projects/${projectId}/scripts`),
  reviewProject: (projectId: string, action: "approve" | "reject", comment?: string) =>
    fetchJSON<{ status: string }>(`/review/${projectId}`, {
      method: "POST",
      body: JSON.stringify({ action, comment }),
    }),
  publishProject: (projectId: string, platform: string) =>
    fetchJSON<PublishRecord>(`/publish/${projectId}`, {
      method: "POST",
      body: JSON.stringify({ platform }),
    }),
  getPublishRecords: (projectId: string) =>
    fetchJSON<PublishRecord[]>(`/publish/${projectId}/records`),
  // Settings
  getKeys: () => fetchJSON<Record<string, KeyInfo>>("/settings/keys"),
  updateKeys: (updates: Record<string, string>) =>
    fetchJSON<{ updated: string[] }>("/settings/keys", {
      method: "PUT",
      body: JSON.stringify(updates),
    }),
  testKey: (service: string) =>
    fetchJSON<TestResult>(`/settings/keys/test/${service}`, { method: "POST" }),
  // Dashboard
  getDashboardStats: () => fetchJSON<DashboardStats>("/dashboard/stats"),
  getPerformanceData: () => fetchJSON<PerformanceData>("/dashboard/performance"),
  triggerSyncStats: () =>
    fetchJSON<{ status: string }>("/dashboard/sync-stats", { method: "POST" }),
  triggerAnalyze: () =>
    fetchJSON<{ status: string }>("/dashboard/analyze", { method: "POST" }),
  getInsights: () =>
    fetchJSON<Record<string, InsightEntry[]>>("/dashboard/insights"),
  getRecommendations: () =>
    fetchJSON<{ style_recommendations: Record<string, unknown[]>; source_effectiveness: unknown[] }>(
      "/dashboard/recommendations"
    ),
  // Batch & AB
  batchCreateProjects: (hotspotIds: string[]) =>
    fetchJSON<Project[]>("/projects/batch", {
      method: "POST",
      body: JSON.stringify({ hotspot_ids: hotspotIds }),
    }),
  createABTest: (hotspotId: string, variantCount = 2) =>
    fetchJSON<Project[]>("/projects/ab-test", {
      method: "POST",
      body: JSON.stringify({ hotspot_id: hotspotId, variant_count: variantCount }),
    }),
  getABTestResults: (groupId: string) =>
    fetchJSON<ABTestResult>(`/projects/ab-test/${groupId}`),
};
