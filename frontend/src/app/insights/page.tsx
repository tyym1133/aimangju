"use client";

import { useEffect, useState } from "react";
import { api, type InsightEntry } from "@/lib/api";

const DIM_LABELS: Record<string, string> = {
  source: "热点来源",
  platform: "发布平台",
  style: "画风",
  bgm_mood: "BGM情绪",
};

export default function InsightsPage() {
  const [insights, setInsights] = useState<Record<string, InsightEntry[]>>({});
  const [analyzing, setAnalyzing] = useState(false);

  useEffect(() => {
    api.getInsights().then(setInsights).catch(console.error);
  }, []);

  const handleAnalyze = async () => {
    setAnalyzing(true);
    try {
      await api.triggerAnalyze();
      alert("分析任务已触发，稍后刷新查看结果");
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">内容效果洞察</h1>
        <button
          onClick={handleAnalyze}
          disabled={analyzing}
          className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 disabled:opacity-50 text-sm"
        >
          {analyzing ? "分析中..." : "重新分析"}
        </button>
      </div>

      {Object.keys(insights).length === 0 && (
        <div className="bg-white rounded-lg shadow p-8 text-center text-gray-400">
          暂无洞察数据，请先发布视频并同步数据后触发分析
        </div>
      )}

      {Object.entries(insights).map(([dim, entries]) => (
        <div key={dim} className="mb-8">
          <h2 className="text-lg font-semibold mb-3">
            {DIM_LABELS[dim] || dim}
          </h2>
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left px-4 py-2">维度值</th>
                  <th className="text-right px-4 py-2">样本数</th>
                  <th className="text-right px-4 py-2">平均播放</th>
                  <th className="text-right px-4 py-2">平均点赞</th>
                  <th className="text-right px-4 py-2">平均评论</th>
                  <th className="text-right px-4 py-2">平均分享</th>
                  <th className="text-right px-4 py-2">效果评分</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((e) => (
                  <tr key={e.value} className="border-t">
                    <td className="px-4 py-2 font-medium">{e.value}</td>
                    <td className="px-4 py-2 text-right">{e.sample_count}</td>
                    <td className="px-4 py-2 text-right">
                      {e.avg_views.toLocaleString()}
                    </td>
                    <td className="px-4 py-2 text-right">
                      {e.avg_likes.toLocaleString()}
                    </td>
                    <td className="px-4 py-2 text-right">
                      {e.avg_comments.toLocaleString()}
                    </td>
                    <td className="px-4 py-2 text-right">
                      {e.avg_shares.toLocaleString()}
                    </td>
                    <td className="px-4 py-2 text-right font-bold">
                      <span
                        className={
                          e.effectiveness_score >= 50
                            ? "text-green-600"
                            : e.effectiveness_score >= 20
                              ? "text-yellow-600"
                              : "text-red-500"
                        }
                      >
                        {e.effectiveness_score}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </div>
  );
}
