"use client";

import { useEffect, useState } from "react";
import { api, type Project } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  script_pending_review: "bg-orange-100 text-orange-700",
  final_pending_review: "bg-orange-100 text-orange-700",
  published: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-700",
};

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [filter, setFilter] = useState<string>("");

  useEffect(() => {
    api.listProjects().then(setProjects).catch(console.error);
  }, []);

  const filtered = filter
    ? projects.filter((p) => p.status === filter || p.variant_group === filter)
    : projects;

  const abGroups = [...new Set(projects.map((p) => p.variant_group).filter(Boolean))];

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">项目管理</h1>
        <div className="flex gap-2 text-sm">
          <button
            onClick={() => setFilter("")}
            className={`px-3 py-1 rounded ${!filter ? "bg-indigo-600 text-white" : "bg-gray-100"}`}
          >
            全部 ({projects.length})
          </button>
          {abGroups.length > 0 && (
            <select
              value={filter.startsWith("ab_") ? filter : ""}
              onChange={(e) => setFilter(e.target.value)}
              className="px-3 py-1 rounded border text-sm"
            >
              <option value="">A/B测试分组</option>
              {abGroups.map((g) => (
                <option key={g} value={g!}>
                  {g!.slice(0, 20)}...
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="text-left px-4 py-2">项目ID</th>
              <th className="text-left px-4 py-2">状态</th>
              <th className="text-left px-4 py-2">A/B分组</th>
              <th className="text-left px-4 py-2">错误信息</th>
              <th className="text-left px-4 py-2">创建时间</th>
              <th className="text-left px-4 py-2">更新时间</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((p) => (
              <tr key={p.id} className="border-t hover:bg-gray-50">
                <td className="px-4 py-2">
                  <a href={`/projects/${p.id}`} className="text-indigo-600 hover:underline">
                    {p.id.slice(0, 8)}...
                  </a>
                </td>
                <td className="px-4 py-2">
                  <span
                    className={`px-2 py-0.5 rounded text-xs ${STATUS_COLORS[p.status] || "bg-gray-100 text-gray-700"}`}
                  >
                    {p.status}
                  </span>
                </td>
                <td className="px-4 py-2">
                  {p.variant_group ? (
                    <button
                      onClick={() => setFilter(p.variant_group!)}
                      className="px-2 py-0.5 bg-purple-100 text-purple-700 rounded text-xs hover:bg-purple-200"
                    >
                      {p.variant_group.slice(0, 16)}...
                    </button>
                  ) : (
                    <span className="text-gray-300">-</span>
                  )}
                </td>
                <td className="px-4 py-2 text-red-500 text-xs max-w-xs truncate">
                  {p.error_message || "-"}
                </td>
                <td className="px-4 py-2 text-gray-500">
                  {new Date(p.created_at).toLocaleString("zh-CN")}
                </td>
                <td className="px-4 py-2 text-gray-500">
                  {new Date(p.updated_at).toLocaleString("zh-CN")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
