"use client";

import { useEffect, useState } from "react";
import { api, type KeyInfo, type TestResult } from "@/lib/api";

// 密钥字段分组和对应的测试服务名
const KEY_GROUPS = [
  {
    title: "LLM (大语言模型)",
    testService: "anthropic",
    fields: ["anthropic_api_key"],
  },
  {
    title: "DeepSeek",
    testService: "deepseek",
    fields: ["deepseek_api_key"],
  },
  {
    title: "OpenAI兼容接口 (DeepSeek/通义千问等)",
    testService: "openai_compatible",
    fields: [
      "openai_compatible_api_key",
      "openai_compatible_base_url",
      "openai_compatible_model",
    ],
  },
  {
    title: "视频生成",
    testService: "kling",
    fields: ["kling_api_key", "kling_api_secret", "video_generator_primary", "video_generator_fallback", "enable_lip_sync"],
  },
  {
    title: "Seedance视频生成",
    testService: "seedance",
    fields: ["seedance_api_key"],
  },
  {
    title: "Runway视频生成",
    testService: "runway",
    fields: ["runway_api_key"],
  },
  {
    title: "对象存储 (阿里云OSS)",
    testService: "oss",
    fields: ["oss_access_key_id", "oss_access_key_secret", "oss_bucket_name", "oss_endpoint"],
  },
  {
    title: "B站",
    testService: "bilibili",
    fields: ["bilibili_access_token"],
  },
  {
    title: "抖音",
    testService: "douyin",
    fields: ["douyin_access_token"],
  },
  {
    title: "快手",
    testService: "kuaishou",
    fields: ["kuaishou_access_token"],
  },
];

// 敏感字段（输入时用password类型）
const SENSITIVE_FIELDS = new Set([
  "anthropic_api_key",
  "deepseek_api_key",
  "kling_api_key",
  "kling_api_secret",
  "seedance_api_key",
  "runway_api_key",
  "bilibili_access_token",
  "douyin_access_token",
  "kuaishou_access_token",
  "oss_access_key_id",
  "oss_access_key_secret",
  "openai_compatible_api_key",
]);

const LLM_OPTIONS = [
  { value: "claude", label: "Claude (Anthropic)" },
  { value: "deepseek", label: "DeepSeek" },
  { value: "openai_compatible", label: "OpenAI兼容接口" },
];

// Boolean toggle fields
const BOOLEAN_FIELDS = new Set(["enable_lip_sync"]);

export default function SettingsPage() {
  const [keys, setKeys] = useState<Record<string, KeyInfo>>({});
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState<Set<string>>(new Set());
  const [testResults, setTestResults] = useState<Record<string, TestResult>>({});
  const [testing, setTesting] = useState<Set<string>>(new Set());
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.getKeys().then(setKeys).catch(console.error);
  }, []);

  const switchProvider = async (value: string) => {
    await api.updateKeys({ llm_provider: value });
    const updated = await api.getKeys();
    setKeys(updated);
  };

  const startEdit = (field: string) => {
    setEditing((prev) => new Set(prev).add(field));
    setEdits((prev) => ({ ...prev, [field]: "" }));
  };

  const cancelEdit = (field: string) => {
    setEditing((prev) => {
      const next = new Set(prev);
      next.delete(field);
      return next;
    });
    setEdits((prev) => {
      const next = { ...prev };
      delete next[field];
      return next;
    });
  };

  const saveField = async (field: string) => {
    setSaving(true);
    try {
      await api.updateKeys({ [field]: edits[field] });
      // 刷新显示
      const updated = await api.getKeys();
      setKeys(updated);
      cancelEdit(field);
    } catch (e) {
      alert("保存失败: " + e);
    }
    setSaving(false);
  };

  const testService = async (service: string) => {
    setTesting((prev) => new Set(prev).add(service));
    setTestResults((prev) => {
      const next = { ...prev };
      delete next[service];
      return next;
    });
    try {
      const result = await api.testKey(service);
      setTestResults((prev) => ({ ...prev, [service]: result }));
    } catch (e) {
      setTestResults((prev) => ({
        ...prev,
        [service]: { success: false, error: String(e) },
      }));
    }
    setTesting((prev) => {
      const next = new Set(prev);
      next.delete(service);
      return next;
    });
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">API密钥设置</h1>
      <p className="text-gray-500 text-sm mb-6">
        配置各服务的API密钥。修改后自动保存到.env文件，重启后依然生效。
      </p>

      {/* 当前使用的 LLM */}
      <div className="bg-white rounded-lg shadow p-5 mb-6">
        <div className="flex items-center gap-4">
          <label className="font-semibold text-lg shrink-0">当前LLM</label>
          <select
            value={keys.llm_provider?.value || "claude"}
            onChange={(e) => switchProvider(e.target.value)}
            className="border rounded px-3 py-1.5 text-sm"
          >
            {LLM_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <span className="text-gray-400 text-sm">选择后立即切换，脚本生成将使用所选模型</span>
        </div>
      </div>

      <div className="space-y-6">
        {KEY_GROUPS.map((group) => {
          const result = testResults[group.testService];
          return (
            <div key={group.title} className="bg-white rounded-lg shadow p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-semibold text-lg">{group.title}</h2>
                <div className="flex items-center gap-3">
                  {result && (
                    <span
                      className={`text-sm px-2 py-0.5 rounded ${
                        result.success
                          ? "bg-green-100 text-green-700"
                          : "bg-red-100 text-red-700"
                      }`}
                    >
                      {result.success ? result.detail : result.error}
                    </span>
                  )}
                  <button
                    onClick={() => testService(group.testService)}
                    disabled={testing.has(group.testService)}
                    className="px-3 py-1.5 bg-blue-600 text-white rounded text-sm hover:bg-blue-700 disabled:opacity-50"
                  >
                    {testing.has(group.testService) ? "测试中..." : "测试连通性"}
                  </button>
                </div>
              </div>

              <div className="space-y-3">
                {group.fields.map((field) => {
                  const info = keys[field];
                  if (!info) return null;
                  const isEditing = editing.has(field);
                  const isSensitive = SENSITIVE_FIELDS.has(field);

                  return (
                    <div key={field} className="flex items-center gap-3">
                      <label className="w-48 text-sm text-gray-600 shrink-0">{info.label}</label>

                      {BOOLEAN_FIELDS.has(field) ? (
                        <button
                          onClick={async () => {
                            const newVal = info.value === "True" ? "false" : "true";
                            await api.updateKeys({ [field]: newVal });
                            const updated = await api.getKeys();
                            setKeys(updated);
                          }}
                          className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                            info.value === "True" ? "bg-indigo-600" : "bg-gray-300"
                          }`}
                        >
                          <span
                            className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                              info.value === "True" ? "translate-x-6" : "translate-x-1"
                            }`}
                          />
                        </button>
                      ) : isEditing ? (
                        <>
                          <input
                            type={isSensitive ? "password" : "text"}
                            value={edits[field] || ""}
                            onChange={(e) =>
                              setEdits((prev) => ({ ...prev, [field]: e.target.value }))
                            }
                            placeholder={`输入新的${info.label}`}
                            className="flex-1 border rounded px-3 py-1.5 text-sm"
                            autoComplete="off"
                          />
                          <button
                            onClick={() => saveField(field)}
                            disabled={saving}
                            className="px-3 py-1.5 bg-green-600 text-white rounded text-sm hover:bg-green-700 disabled:opacity-50"
                          >
                            保存
                          </button>
                          <button
                            onClick={() => cancelEdit(field)}
                            className="px-3 py-1.5 bg-gray-200 text-gray-700 rounded text-sm hover:bg-gray-300"
                          >
                            取消
                          </button>
                        </>
                      ) : (
                        <>
                          <span
                            className={`flex-1 text-sm font-mono ${
                              info.configured ? "text-gray-700" : "text-red-400"
                            }`}
                          >
                            {info.configured ? info.value : "未配置"}
                          </span>
                          <button
                            onClick={() => startEdit(field)}
                            className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded text-sm hover:bg-gray-200"
                          >
                            修改
                          </button>
                        </>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
