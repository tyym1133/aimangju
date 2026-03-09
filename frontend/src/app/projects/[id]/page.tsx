"use client";

import { useEffect, useState, useRef } from "react";
import { useParams } from "next/navigation";
import { api, type ProjectDetail, type VideoConfig } from "@/lib/api";

const PIPELINE_STEPS = [
  { key: "hotspot_detected", label: "热点" },
  { key: "script_generating", label: "生成脚本" },
  { key: "script_pending_review", label: "脚本审核" },
  { key: "script_approved", label: "脚本通过" },
  { key: "video_generating", label: "生成视频" },
  { key: "video_segments_ready", label: "片段就绪" },
  { key: "post_processing", label: "后期合成" },
  { key: "final_pending_review", label: "成品审核" },
  { key: "final_approved", label: "成品通过" },
  { key: "publishing", label: "发布中" },
  { key: "published", label: "已发布" },
];

const PROCESSING_STATES = new Set([
  "script_generating", "video_generating", "post_processing", "publishing",
]);

const SEG_STATUS_COLORS: Record<string, string> = {
  completed: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-700",
  submitted: "bg-yellow-100 text-yellow-700",
  pending: "bg-gray-100 text-gray-500",
};

const ADVANCE_LABELS: Record<string, string> = {
  hotspot_detected: "生成脚本",
  script_approved: "生成视频",
  video_segments_ready: "合成视频",
  final_approved: "发布视频",
};

export default function ProjectDetailPage() {
  const params = useParams();
  const id = params.id as string;
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [advancing, setAdvancing] = useState(false);
  const [polling, setPolling] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [vcfg, setVcfg] = useState<VideoConfig>({
    model_name: "kling-v2-master", mode: "std", duration: 5, aspect_ratio: "9:16",
  });
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const logCursorRef = useRef(0);
  const logEndRef = useRef<HTMLDivElement | null>(null);

  const load = () => {
    if (id) api.getProject(id).then((p) => {
      setProject(p);
      if (p.video_config) setVcfg((prev) => ({ ...prev, ...p.video_config }));
    }).catch(console.error);
  };

  const loadLogs = () => {
    if (!id) return;
    api.getProjectLogs(id, logCursorRef.current).then((res) => {
      if (res.logs.length > 0) {
        setLogs((prev) => [...prev, ...res.logs]);
        logCursorRef.current = res.next;
        setTimeout(() => logEndRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
      }
    }).catch(() => {});
  };

  useEffect(load, [id]);
  useEffect(loadLogs, [id]);

  // 处理中状态或手动触发后自动轮询
  const shouldPoll = polling || (project && PROCESSING_STATES.has(project.status));
  useEffect(() => {
    if (timerRef.current) clearInterval(timerRef.current);
    if (shouldPoll) {
      loadLogs(); // 立即加载一次
      timerRef.current = setInterval(() => { load(); loadLogs(); }, 3000);
    }
    return () => { if (timerRef.current) clearInterval(timerRef.current); };
  }, [shouldPoll, project?.status]);

  // 当状态不再是处理中时，停止手动轮询
  useEffect(() => {
    if (project && !PROCESSING_STATES.has(project.status)) {
      setPolling(false);
    }
  }, [project?.status]);

  const handleAdvance = async () => {
    setAdvancing(true);
    try {
      // 生成视频前保存视频配置
      if (project?.status === "script_approved") {
        await api.updateVideoConfig(id, vcfg);
      }
      await api.advanceProject(id);
      setPolling(true);
      setTimeout(load, 1000);
    } catch (e) {
      alert("操作失败: " + e);
    }
    setAdvancing(false);
  };

  const handleRetry = async () => {
    setAdvancing(true);
    try {
      await api.retryProject(id);
      setPolling(true);
      setTimeout(load, 1000);
    } catch (e) {
      alert("重试失败: " + e);
    }
    setAdvancing(false);
  };

  const handleReview = async (action: "approve" | "reject") => {
    try {
      await api.reviewProject(id, action);
      if (action === "approve") {
        setPolling(true);
        setTimeout(load, 1000);
      } else {
        load();
      }
    } catch (e) {
      alert("操作失败: " + e);
    }
  };

  if (!project) return <div className="text-gray-400 py-10 text-center">加载中...</div>;

  const script = project.scripts[0];
  const advanceLabel = ADVANCE_LABELS[project.status];
  const processing = PROCESSING_STATES.has(project.status);
  const isPendingReview = project.status.includes("pending_review");
  const currentStepIdx = PIPELINE_STEPS.findIndex((s) => s.key === project.status);
  const isFailed = project.status === "failed";

  return (
    <div>
      {/* 头部 */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold">{project.hotspot_title || "项目详情"}</h1>
          <p className="text-gray-400 text-sm mt-1">{project.id}</p>
        </div>
        <div className="flex items-center gap-3">
          {isFailed && (
            <button
              onClick={handleRetry}
              disabled={advancing}
              className="px-4 py-1.5 bg-orange-600 text-white rounded text-sm hover:bg-orange-700 disabled:opacity-50"
            >
              {advancing ? "处理中..." : "重试"}
            </button>
          )}
          {advanceLabel && (
            <button
              onClick={handleAdvance}
              disabled={advancing}
              className="px-4 py-1.5 bg-indigo-600 text-white rounded text-sm hover:bg-indigo-700 disabled:opacity-50"
            >
              {advancing ? "处理中..." : advanceLabel}
            </button>
          )}
          {isPendingReview && (
            <>
              <button
                onClick={() => handleReview("approve")}
                className="px-4 py-1.5 bg-green-600 text-white rounded text-sm hover:bg-green-700"
              >
                审核通过
              </button>
              <button
                onClick={() => handleReview("reject")}
                className="px-4 py-1.5 bg-red-600 text-white rounded text-sm hover:bg-red-700"
              >
                拒绝
              </button>
            </>
          )}
          {(processing || polling) && (
            <span className="text-sm text-blue-600 animate-pulse">自动刷新中...</span>
          )}
        </div>
      </div>

      {/* 流程进度条 */}
      <div className="bg-white rounded-lg shadow p-4 mb-6 overflow-x-auto">
        <div className="flex items-center gap-1 min-w-max">
          {PIPELINE_STEPS.map((step, i) => {
            const done = !isFailed && currentStepIdx >= i;
            const active = step.key === project.status;
            return (
              <div key={step.key} className="flex items-center">
                {i > 0 && (
                  <div className={`w-6 h-0.5 ${done ? "bg-indigo-500" : "bg-gray-200"}`} />
                )}
                <div
                  className={`px-2 py-1 rounded text-xs whitespace-nowrap ${
                    active
                      ? processing
                        ? "bg-blue-100 text-blue-700 font-bold animate-pulse"
                        : "bg-indigo-100 text-indigo-700 font-bold"
                      : done
                        ? "bg-indigo-50 text-indigo-600"
                        : "bg-gray-50 text-gray-400"
                  }`}
                >
                  {step.label}
                </div>
              </div>
            );
          })}
          {isFailed && (
            <div className="flex items-center">
              <div className="w-6 h-0.5 bg-red-300" />
              <div className="px-2 py-1 rounded text-xs bg-red-100 text-red-700 font-bold">失败</div>
            </div>
          )}
        </div>
      </div>

      {project.error_message && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 mb-6 text-sm">
          {project.error_message}
        </div>
      )}

      {/* 处理中提示 */}
      {processing && (
        <div className="bg-blue-50 border border-blue-200 text-blue-700 rounded-lg p-3 mb-6 text-sm">
          {project.status === "script_generating" && "正在调用 LLM 生成脚本，通常需要 1-2 分钟..."}
          {project.status === "video_generating" && "正在生成视频片段，每帧需要数分钟，请耐心等待..."}
          {project.status === "post_processing" && "正在合成最终视频（TTS配音 + 字幕 + BGM）..."}
          {project.status === "publishing" && "正在发布到目标平台..."}
        </div>
      )}

      {/* 实时日志 */}
      {logs.length > 0 && (
        <div className="bg-gray-900 rounded-lg shadow p-4 mb-6">
          <h2 className="text-gray-400 text-xs font-mono mb-2">实时日志</h2>
          <div className="font-mono text-xs text-green-400 max-h-48 overflow-y-auto space-y-0.5">
            {logs.map((line, i) => (
              <div key={i}>{line}</div>
            ))}
            <div ref={logEndRef} />
          </div>
        </div>
      )}

      {/* 时间线 */}
      <div className="bg-white rounded-lg shadow p-4 mb-6">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="text-gray-500">创建时间：</span>
            {new Date(project.created_at).toLocaleString("zh-CN")}
          </div>
          <div>
            <span className="text-gray-500">更新时间：</span>
            {new Date(project.updated_at).toLocaleString("zh-CN")}
          </div>
        </div>
      </div>

      {/* 脚本 */}
      {script && (
        <div className="bg-white rounded-lg shadow p-5 mb-6">
          <h2 className="font-semibold text-lg mb-3">
            脚本: {script.title}
            <span className="text-sm text-gray-400 ml-2">v{script.version}</span>
          </h2>
          <div className="text-sm text-gray-500 mb-4">
            画风: {script.style || "-"} | BGM: {script.bgm_mood || "-"}
          </div>

          <h3 className="text-sm font-medium mb-2">角色 ({script.characters.length})</h3>
          <div className="grid grid-cols-2 gap-2 mb-4">
            {script.characters.map((c) => (
              <div key={c.id} className="p-2 bg-gray-50 rounded text-sm">
                <div className="font-medium">{c.name}</div>
                <div className="text-xs text-gray-500 mt-0.5">{c.appearance}</div>
              </div>
            ))}
          </div>

          <h3 className="text-sm font-medium mb-2">分镜 ({script.frames.length}帧)</h3>
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {script.frames.map((f) => (
              <div key={f.frame_id} className="p-2 border rounded text-sm">
                <div className="flex justify-between text-xs text-gray-400">
                  <span>#{f.frame_id}</span>
                  <span>{f.camera_angle} | {f.emotion} | {f.duration}s</span>
                </div>
                <div className="text-gray-600 mt-1">{f.scene_description}</div>
                {f.dialogue && (
                  <div className="text-indigo-700 mt-1">「{f.dialogue}」</div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 视频生成配置 — 在脚本通过后、生成视频前显示 */}
      {project.status === "script_approved" && (
        <div className="bg-white rounded-lg shadow p-5 mb-6">
          <h2 className="font-semibold text-lg mb-4">视频生成配置</h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-gray-600 mb-1">模型</label>
              <select value={vcfg.model_name} onChange={(e) => setVcfg({ ...vcfg, model_name: e.target.value })}
                className="w-full border rounded px-3 py-1.5 text-sm">
                <option value="kling-v2-master">Kling V2 Master (最新，推荐)</option>
                <option value="kling-v1-6">Kling V1.6</option>
                <option value="kling-v1">Kling V1</option>
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">生成模式</label>
              <select value={vcfg.mode} onChange={(e) => setVcfg({ ...vcfg, mode: e.target.value })}
                className="w-full border rounded px-3 py-1.5 text-sm">
                <option value="std">标准模式 (快速)</option>
                <option value="pro">专业模式 (效果更好，更慢)</option>
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">每帧时长</label>
              <select value={vcfg.duration} onChange={(e) => setVcfg({ ...vcfg, duration: Number(e.target.value) })}
                className="w-full border rounded px-3 py-1.5 text-sm">
                <option value={5}>5 秒</option>
                <option value={10}>10 秒</option>
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">画面比例</label>
              <select value={vcfg.aspect_ratio} onChange={(e) => setVcfg({ ...vcfg, aspect_ratio: e.target.value })}
                className="w-full border rounded px-3 py-1.5 text-sm">
                <option value="9:16">9:16 竖屏 (抖音/快手)</option>
                <option value="16:9">16:9 横屏 (B站/YouTube)</option>
                <option value="1:1">1:1 方形 (小红书)</option>
              </select>
            </div>
          </div>
          <p className="text-xs text-gray-400 mt-3">配置好后点击上方「生成视频」按钮开始</p>
        </div>
      )}

      {/* 视频片段 */}
      {project.video_segments.length > 0 && (
        <div className="bg-white rounded-lg shadow p-5 mb-6">
          <h2 className="font-semibold mb-3">
            视频片段 ({project.video_segments.length})
          </h2>
          <div className="grid grid-cols-3 gap-3">
            {project.video_segments.map((seg) => (
              <div key={seg.id} className="border rounded p-3">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm font-medium">帧 {seg.frame_index}</span>
                  <span
                    className={`px-2 py-0.5 rounded text-xs ${SEG_STATUS_COLORS[seg.status] || "bg-gray-100"}`}
                  >
                    {seg.status}
                  </span>
                </div>
                <div className="text-xs text-gray-400">{seg.generator_name}</div>
                {seg.video_url && (
                  <video
                    src={seg.video_url}
                    controls
                    className="w-full mt-2 rounded bg-black"
                    style={{ maxHeight: 200 }}
                  />
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 最终视频 */}
      {project.final_videos.length > 0 && (
        <div className="bg-white rounded-lg shadow p-5 mb-6">
          <h2 className="font-semibold mb-3">成品视频</h2>
          {project.final_videos.map((fv) => (
            <div key={fv.id}>
              <video
                src={fv.video_url}
                controls
                className="w-full max-w-lg rounded bg-black"
                style={{ maxHeight: 400 }}
              />
              <div className="text-sm text-gray-500 mt-2">
                {fv.duration_seconds && `${fv.duration_seconds}s`}
                {fv.resolution && ` | ${fv.resolution}`}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 发布记录 */}
      {project.publish_records.length > 0 && (
        <div className="bg-white rounded-lg shadow p-5">
          <h2 className="font-semibold mb-3">发布记录</h2>
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-3 py-1.5">平台</th>
                <th className="text-left px-3 py-1.5">状态</th>
                <th className="text-left px-3 py-1.5">链接</th>
                <th className="text-left px-3 py-1.5">时间</th>
              </tr>
            </thead>
            <tbody>
              {project.publish_records.map((r) => (
                <tr key={r.id} className="border-t">
                  <td className="px-3 py-1.5">{r.platform}</td>
                  <td className="px-3 py-1.5">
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
                  <td className="px-3 py-1.5">
                    {r.publish_url ? (
                      <a href={r.publish_url} target="_blank" className="text-indigo-600 hover:underline">
                        查看
                      </a>
                    ) : "-"}
                  </td>
                  <td className="px-3 py-1.5 text-gray-500">
                    {r.published_at ? new Date(r.published_at).toLocaleString("zh-CN") : "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
