"use client";

import { useEffect, useState } from "react";
import {
  api,
  type DashboardStats,
  type PerformanceData,
} from "@/lib/api";

const STATUS_LABELS: Record<string, string> = {
  hotspot_detected: "热点已检测",
  script_generating: "脚本生成中",
  script_pending_review: "待脚本审核",
  script_approved: "脚本已通过",
  video_generating: "视频生成中",
  video_segments_ready: "视频片段就绪",
  post_processing: "后期合成中",
  final_pending_review: "待成品审核",
  final_approved: "成品已通过",
  publishing: "发布中",
  published: "已发布",
  failed: "失败",
};

const PLATFORM_LABELS: Record<string, string> = {
  bilibili: "B站",
  douyin: "抖音",
  kuaishou: "快手",
  xiaohongshu: "小红书",
};

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [perf, setPerf] = useState<PerformanceData | null>(null);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    api.getDashboardStats().then(setStats).catch(console.error);
    api.getPerformanceData().then(setPerf).catch(console.error);
  }, []);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await api.triggerSyncStats();
    } finally {
      setSyncing(false);
    }
  };

  const pendingReview =
    (stats?.project_status["script_pending_review"] || 0) +
    (stats?.project_status["final_pending_review"] || 0);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">仪表盘</h1>
        <button
          onClick={handleSync}
          disabled={syncing}
          className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 disabled:opacity-50 text-sm"
        >
          {syncing ? "同步中..." : "同步平台数据"}
        </button>
      </div>

      {/* 概览卡片 */}
      <div className="grid grid-cols-5 gap-4 mb-8">
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-sm text-gray-500">热点总数</div>
          <div className="text-3xl font-bold">{stats?.hotspot_count ?? "-"}</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-sm text-gray-500">总项目数</div>
          <div className="text-3xl font-bold">{stats?.total_projects ?? "-"}</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-sm text-gray-500">待审核</div>
          <div className="text-3xl font-bold text-orange-500">{pendingReview}</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-sm text-gray-500">已发布</div>
          <div className="text-3xl font-bold text-green-500">
            {stats?.total_published ?? "-"}
          </div>
        </div>
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-sm text-gray-500">失败</div>
          <div className="text-3xl font-bold text-red-500">
            {stats?.project_status["failed"] || 0}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6 mb-8">
        {/* 项目状态分布 */}
        <div>
          <h2 className="text-lg font-semibold mb-3">项目状态分布</h2>
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left px-4 py-2">状态</th>
                  <th className="text-right px-4 py-2">数量</th>
                </tr>
              </thead>
              <tbody>
                {stats &&
                  Object.entries(stats.project_status).map(([status, count]) => (
                    <tr key={status} className="border-t">
                      <td className="px-4 py-2">
                        {STATUS_LABELS[status] || status}
                      </td>
                      <td className="px-4 py-2 text-right">{count}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* 各平台发布统计 */}
        <div>
          <h2 className="text-lg font-semibold mb-3">各平台发布统计</h2>
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left px-4 py-2">平台</th>
                  <th className="text-right px-4 py-2">已发布</th>
                </tr>
              </thead>
              <tbody>
                {stats &&
                  Object.entries(stats.publish_counts).map(([platform, count]) => (
                    <tr key={platform} className="border-t">
                      <td className="px-4 py-2">
                        {PLATFORM_LABELS[platform] || platform}
                      </td>
                      <td className="px-4 py-2 text-right">{count}</td>
                    </tr>
                  ))}
                {stats && Object.keys(stats.publish_counts).length === 0 && (
                  <tr>
                    <td colSpan={2} className="px-4 py-4 text-center text-gray-400">
                      暂无发布数据
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* 发布效果数据 */}
      <h2 className="text-lg font-semibold mb-3">发布效果数据</h2>
      {perf && (
        <div className="grid grid-cols-4 gap-4 mb-4">
          {["views", "likes", "comments", "shares"].map((key) => (
            <div key={key} className="bg-white rounded-lg shadow p-3 text-center">
              <div className="text-sm text-gray-500">
                {{ views: "播放量", likes: "点赞", comments: "评论", shares: "分享" }[key]}
              </div>
              <div className="text-2xl font-bold">
                {(perf.totals[key] || 0).toLocaleString()}
              </div>
            </div>
          ))}
        </div>
      )}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="text-left px-4 py-2">标题</th>
              <th className="text-left px-4 py-2">平台</th>
              <th className="text-right px-4 py-2">播放</th>
              <th className="text-right px-4 py-2">点赞</th>
              <th className="text-right px-4 py-2">评论</th>
              <th className="text-right px-4 py-2">分享</th>
              <th className="text-left px-4 py-2">发布时间</th>
            </tr>
          </thead>
          <tbody>
            {perf?.records.map((r) => (
              <tr key={r.id} className="border-t">
                <td className="px-4 py-2">
                  {r.publish_url ? (
                    <a
                      href={r.publish_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-500 hover:underline"
                    >
                      {r.title || "无标题"}
                    </a>
                  ) : (
                    r.title || "无标题"
                  )}
                </td>
                <td className="px-4 py-2">
                  {PLATFORM_LABELS[r.platform] || r.platform}
                </td>
                <td className="px-4 py-2 text-right">
                  {(r.stats.views || 0).toLocaleString()}
                </td>
                <td className="px-4 py-2 text-right">
                  {(r.stats.likes || 0).toLocaleString()}
                </td>
                <td className="px-4 py-2 text-right">
                  {(r.stats.comments || 0).toLocaleString()}
                </td>
                <td className="px-4 py-2 text-right">
                  {(r.stats.shares || 0).toLocaleString()}
                </td>
                <td className="px-4 py-2 text-gray-500">
                  {r.published_at
                    ? new Date(r.published_at).toLocaleString("zh-CN")
                    : "-"}
                </td>
              </tr>
            ))}
            {perf?.records.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-4 text-center text-gray-400">
                  暂无发布效果数据
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
