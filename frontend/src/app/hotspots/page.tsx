"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, type Hotspot } from "@/lib/api";

export default function HotspotsPage() {
  const router = useRouter();
  const [hotspots, setHotspots] = useState<Hotspot[]>([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState<Set<string>>(new Set());

  const load = () => api.listHotspots(50).then(setHotspots).catch(console.error);

  useEffect(() => { load(); }, []);

  const handleCrawl = async () => {
    setLoading(true);
    await api.triggerCrawl();
    setLoading(false);
    setTimeout(load, 3000);
  };

  const handleCreateProject = async (hotspotId: string) => {
    const project = await api.createProject(hotspotId);
    router.push(`/projects/${project.id}`);
  };

  const handleBatchCreate = async () => {
    if (selected.size === 0) return;
    await api.batchCreateProjects(Array.from(selected));
    alert(`已批量创建 ${selected.size} 个项目`);
    setSelected(new Set());
  };

  const handleABTest = async (hotspotId: string) => {
    const count = prompt("生成几个变体？（2-5）", "2");
    if (!count) return;
    const projects = await api.createABTest(hotspotId, parseInt(count));
    alert(`A/B测试已创建，${projects.length} 个变体项目开始生成`);
  };

  const toggleSelect = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">热点池</h1>
        <div className="flex gap-2">
          {selected.size > 0 && (
            <button
              onClick={handleBatchCreate}
              className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 text-sm"
            >
              批量创建 ({selected.size})
            </button>
          )}
          <button
            onClick={handleCrawl}
            disabled={loading}
            className="px-4 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading ? "抓取中..." : "手动抓取"}
          </button>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-2 w-8">
                <input
                  type="checkbox"
                  onChange={(e) => {
                    if (e.target.checked) {
                      setSelected(new Set(hotspots.map((h) => h.id)));
                    } else {
                      setSelected(new Set());
                    }
                  }}
                  checked={selected.size === hotspots.length && hotspots.length > 0}
                />
              </th>
              <th className="text-left px-4 py-2">标题</th>
              <th className="text-left px-4 py-2">来源</th>
              <th className="text-right px-4 py-2">热度</th>
              <th className="text-right px-4 py-2">内容评分</th>
              <th className="text-right px-4 py-2">综合分</th>
              <th className="text-right px-4 py-2">操作</th>
            </tr>
          </thead>
          <tbody>
            {hotspots.map((h) => (
              <tr key={h.id} className="border-t hover:bg-gray-50">
                <td className="px-4 py-2">
                  <input
                    type="checkbox"
                    checked={selected.has(h.id)}
                    onChange={() => toggleSelect(h.id)}
                  />
                </td>
                <td className="px-4 py-2 font-medium">{h.title}</td>
                <td className="px-4 py-2">
                  <span className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded text-xs">
                    {h.source}
                  </span>
                </td>
                <td className="px-4 py-2 text-right">{h.heat_index.toLocaleString()}</td>
                <td className="px-4 py-2 text-right">{h.content_score?.toFixed(1) ?? "-"}</td>
                <td className="px-4 py-2 text-right font-semibold">{h.score.toFixed(2)}</td>
                <td className="px-4 py-2 text-right space-x-1">
                  <button
                    onClick={() => handleCreateProject(h.id)}
                    className="px-3 py-1 bg-green-600 text-white rounded text-xs hover:bg-green-700"
                  >
                    创建项目
                  </button>
                  <button
                    onClick={() => handleABTest(h.id)}
                    className="px-3 py-1 bg-purple-600 text-white rounded text-xs hover:bg-purple-700"
                  >
                    A/B测试
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
