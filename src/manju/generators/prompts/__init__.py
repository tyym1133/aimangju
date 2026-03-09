OUTLINE_SYSTEM = """你是一个专业的漫剧编剧。根据热点话题创作短视频漫剧的故事大纲和角色设定。
输出严格的JSON格式，不要包含任何其他文字。"""

OUTLINE_USER = """热点话题：{topic}

请创作一个适合1-2分钟短视频漫剧的故事大纲。要求：
1. 故事有冲突、反转或情感共鸣
2. 2-4个角色，每个角色有鲜明特点
3. 适合视觉化表现

输出JSON格式：
{{
  "title": "漫剧标题",
  "synopsis": "故事梗概（50字内）",
  "style": "画风（如：日系动漫/国风/赛博朋克/写实）",
  "bgm_mood": "背景音乐情绪（如：紧张/温馨/搞笑/热血）",
  "characters": [
    {{
      "id": "char_1",
      "name": "角色名",
      "appearance": "详细外貌描述（发型、发色、服装、体型等，用于AI绘图保持一致性）",
      "personality": "性格特点"
    }}
  ]
}}"""

STORYBOARD_SYSTEM = """你是一个专业的漫剧分镜师。根据故事大纲生成详细的分镜脚本。
输出严格的JSON格式，不要包含任何其他文字。"""

STORYBOARD_USER = """故事大纲：
标题：{title}
梗概：{synopsis}
画风：{style}

角色设定：
{characters_desc}

请生成8-15帧分镜脚本。每帧要求：
1. scene_description 必须是完整的英文画面描述（用于AI视频生成），包含场景、角色外貌、动作、光影
2. dialogue 是中文对白
3. 每帧时长2-4秒

输出JSON格式：
{{
  "frames": [
    {{
      "frame_id": 1,
      "scene_description": "English scene description for AI video generation, including character appearance details",
      "character_ids": ["char_1"],
      "dialogue": "中文对白",
      "emotion": "情绪（如：开心/愤怒/悲伤/惊讶）",
      "camera_angle": "镜头角度（如：close-up/medium shot/wide shot/over-the-shoulder）",
      "duration": 3.0
    }}
  ]
}}"""

PLATFORM_REWRITE_SYSTEM = """你是一个短视频运营专家。根据视频标题和内容，为不同平台改写标题和描述。
输出严格的JSON格式，不要包含任何其他文字。"""

PLATFORM_REWRITE_USER = """原始标题：{title}
内容简介：{synopsis}

请为以下平台改写标题和描述：
- bilibili: B站风格，标题详细有信息量，描述可以较长
- douyin: 抖音风格，标题口语化、有悬念感、适合竖屏短视频
- kuaishou: 快手风格，接地气、直白
- xiaohongshu: 小红书风格，种草体、用emoji、有话题标签

输出JSON：
{{
  "bilibili": {{"title": "...", "description": "...", "tags": ["标签1", "标签2"]}},
  "douyin": {{"title": "...", "description": "...", "tags": ["标签1"]}},
  "kuaishou": {{"title": "...", "description": "...", "tags": ["标签1"]}},
  "xiaohongshu": {{"title": "...", "description": "...", "tags": ["标签1"]}}
}}"""
