"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, type Project, type Script, type ProjectDetail } from "@/lib/api";

export default function ReviewPage() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState<ProjectDetail | null>(null);
  const [comment, setComment] = useState("");

  const loadProjects = async () => {
    const all = await api.listProjects();
    setProjects(
      all.filter(
        (p) => p.status === "script_pending_review" || p.status === "final_pending_review"
      )
    );
  };

  useEffect(() => { loadProjects(); }, []);

  const selectProject = async (p: Project) => {
    const detail = await api.getProject(p.id);
    setSelected(detail);
  };

  const handleReview = async (action: "approve" | "reject") => {
    if (!selected) return;
    await api.reviewProject(selected.id, action, comment || undefined);
    if (action === "approve") {
      router.push(`/projects/${selected.id}`);
    } else {
      alert("已拒绝");
      setSelected(null);
      setComment("");
      await loadProjects();
    }
  };

  const script = selected?.scripts[0];

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">审核工作台</h1>

      <div className="grid grid-cols-3 gap-6">
        {/* 左侧列表 */}
        <div className="col-span-1">
          <h2 className="font-semibold mb-3">待审核 ({projects.length})</h2>
          <div className="space-y-2">
            {projects.map((p) => (
              <button
                key={p.id}
                onClick={() => selectProject(p)}
                className={`w-full text-left p-3 rounded-lg border ${
                  selected?.id === p.id
                    ? "border-indigo-500 bg-indigo-50"
                    : "border-gray-200 bg-white hover:bg-gray-50"
                }`}
              >
                <div className="text-sm font-medium">{p.id.slice(0, 8)}...</div>
                <div className="text-xs text-gray-500">
                  {p.status === "script_pending_review" ? "脚本审核" : "成品审核"}
                </div>
              </button>
            ))}
            {projects.length === 0 && (
              <p className="text-gray-400 text-sm">暂无待审核项目</p>
            )}
          </div>
        </div>

        {/* 右侧详情 */}
        <div className="col-span-2">
          {!selected && (
            <div className="bg-white rounded-lg shadow p-6 text-center text-gray-400">
              请从左侧选择一个待审核项目
            </div>
          )}

          {/* 脚本审核 */}
          {selected && selected.status === "script_pending_review" && script && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold mb-1">{script.title}</h2>
              <div className="text-sm text-gray-500 mb-4">
                画风: {script.style || "-"} | BGM: {script.bgm_mood || "-"}
              </div>

              <h3 className="font-medium mb-2">角色设定</h3>
              <div className="grid grid-cols-2 gap-3 mb-4">
                {script.characters.map((c) => (
                  <div key={c.id} className="p-3 bg-gray-50 rounded">
                    <div className="font-medium">{c.name}</div>
                    <div className="text-xs text-gray-500">外貌: {c.appearance}</div>
                    <div className="text-xs text-gray-500">性格: {c.personality}</div>
                  </div>
                ))}
              </div>

              <h3 className="font-medium mb-2">分镜 ({script.frames.length}帧)</h3>
              <div className="space-y-3 mb-6 max-h-80 overflow-y-auto">
                {script.frames.map((f) => (
                  <div key={f.frame_id} className="p-3 border rounded">
                    <div className="flex justify-between text-xs text-gray-400 mb-1">
                      <span>帧 {f.frame_id}</span>
                      <span>{f.camera_angle} | {f.emotion} | {f.duration}s</span>
                    </div>
                    <div className="text-sm text-gray-700">{f.scene_description}</div>
                    {f.dialogue && (
                      <div className="text-sm font-medium text-indigo-700 mt-1">
                        「{f.dialogue}」
                      </div>
                    )}
                  </div>
                ))}
              </div>

              <ReviewActions comment={comment} setComment={setComment} onReview={handleReview} />
            </div>
          )}

          {/* 成品审核 */}
          {selected && selected.status === "final_pending_review" && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold mb-4">
                成品视频审核 {script && `— ${script.title}`}
              </h2>

              {selected.final_videos.length > 0 ? (
                <div className="mb-4">
                  <video
                    src={selected.final_videos[0].video_url}
                    controls
                    className="w-full max-w-lg rounded bg-black"
                    style={{ maxHeight: 400 }}
                  />
                  <div className="text-sm text-gray-500 mt-2">
                    {selected.final_videos[0].duration_seconds &&
                      `${selected.final_videos[0].duration_seconds}s`}
                    {selected.final_videos[0].resolution &&
                      ` | ${selected.final_videos[0].resolution}`}
                  </div>
                </div>
              ) : (
                <div className="bg-gray-100 rounded-lg h-48 flex items-center justify-center mb-4">
                  <span className="text-gray-400">视频加载中...</span>
                </div>
              )}

              {/* 视频片段对比 */}
              {selected.video_segments.length > 0 && (
                <details className="mb-4">
                  <summary className="text-sm text-gray-500 cursor-pointer hover:text-gray-700">
                    查看各帧视频片段 ({selected.video_segments.length})
                  </summary>
                  <div className="grid grid-cols-3 gap-2 mt-2">
                    {selected.video_segments.map((seg) => (
                      <div key={seg.id} className="border rounded p-2">
                        <div className="text-xs text-gray-400 mb-1">
                          帧{seg.frame_index} - {seg.status}
                        </div>
                        {seg.video_url && (
                          <video src={seg.video_url} controls className="w-full rounded bg-black" />
                        )}
                      </div>
                    ))}
                  </div>
                </details>
              )}

              <ReviewActions comment={comment} setComment={setComment} onReview={handleReview} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function ReviewActions({
  comment,
  setComment,
  onReview,
}: {
  comment: string;
  setComment: (v: string) => void;
  onReview: (action: "approve" | "reject") => void;
}) {
  return (
    <div className="border-t pt-4">
      <textarea
        value={comment}
        onChange={(e) => setComment(e.target.value)}
        placeholder="审核意见（可选）"
        className="w-full border rounded p-2 text-sm mb-3"
        rows={2}
      />
      <div className="flex gap-3">
        <button
          onClick={() => onReview("approve")}
          className="px-6 py-2 bg-green-600 text-white rounded hover:bg-green-700"
        >
          通过
        </button>
        <button
          onClick={() => onReview("reject")}
          className="px-6 py-2 bg-red-600 text-white rounded hover:bg-red-700"
        >
          拒绝
        </button>
      </div>
    </div>
  );
}
