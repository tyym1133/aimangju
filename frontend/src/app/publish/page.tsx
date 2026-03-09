"use client";

import { useEffect, useState } from "react";
import { api, type Project, type PublishRecord } from "@/lib/api";

const PLATFORMS = [
  { id: "bilibili", name: "B站" },
  { id: "douyin", name: "抖音" },
  { id: "kuaishou", name: "快手" },
  { id: "xiaohongshu", name: "小红书" },
];

export default function PublishPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [records, setRecords] = useState<Record<string, PublishRecord[]>>({});

  useEffect(() => {
    api.listProjects().then((all) => {
      const publishable = all.filter(
        (p) => p.status === "final_approved" || p.status === "published" || p.status === "publishing"
      );
      setProjects(publishable);
      // 加载每个项目的发布记录
      publishable.forEach((p) => {
        api.getPublishRecords(p.id).then((r) => {
          setRecords((prev) => ({ ...prev, [p.id]: r }));
        });
      });
    });
  }, []);

  const handlePublish = async (projectId: string, platform: string) => {
    await api.publishProject(projectId, platform);
    alert(`已提交发布到 ${platform}`);
    const r = await api.getPublishRecords(projectId);
    setRecords((prev) => ({ ...prev, [projectId]: r }));
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">发布管理</h1>

      {projects.length === 0 && (
        <p className="text-gray-400">暂无可发布的项目（需要成品审核通过后才能发布）</p>
      )}

      <div className="space-y-6">
        {projects.map((p) => (
          <div key={p.id} className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <span className="font-medium">项目 {p.id.slice(0, 8)}...</span>
                <span className="ml-3 px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs">
                  {p.status}
                </span>
              </div>
            </div>

            {/* 发布按钮 */}
            {p.status === "final_approved" && (
              <div className="flex gap-3 mb-4">
                {PLATFORMS.map((plat) => (
                  <button
                    key={plat.id}
                    onClick={() => handlePublish(p.id, plat.id)}
                    className="px-4 py-2 bg-indigo-600 text-white rounded text-sm hover:bg-indigo-700"
                  >
                    发布到{plat.name}
                  </button>
                ))}
              </div>
            )}

            {/* 发布记录 */}
            {records[p.id] && records[p.id].length > 0 && (
              <table className="w-full text-sm">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="text-left px-3 py-1">平台</th>
                    <th className="text-left px-3 py-1">状态</th>
                    <th className="text-left px-3 py-1">链接</th>
                    <th className="text-left px-3 py-1">发布时间</th>
                  </tr>
                </thead>
                <tbody>
                  {records[p.id].map((r) => (
                    <tr key={r.id} className="border-t">
                      <td className="px-3 py-1">{r.platform}</td>
                      <td className="px-3 py-1">
                        <span
                          className={`px-2 py-0.5 rounded text-xs ${
                            r.status === "published"
                              ? "bg-green-100 text-green-700"
                              : r.status === "failed"
                                ? "bg-red-100 text-red-700"
                                : "bg-yellow-100 text-yellow-700"
                          }`}
                        >
                          {r.status}
                        </span>
                      </td>
                      <td className="px-3 py-1">
                        {r.publish_url ? (
                          <a
                            href={r.publish_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-indigo-600 hover:underline"
                          >
                            查看
                          </a>
                        ) : (
                          "-"
                        )}
                      </td>
                      <td className="px-3 py-1 text-gray-500">
                        {r.published_at
                          ? new Date(r.published_at).toLocaleString("zh-CN")
                          : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
