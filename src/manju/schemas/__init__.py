from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from manju.core.state_machine import ProjectStatus


# --- Hotspot ---
class HotspotOut(BaseModel):
    id: uuid.UUID
    title: str
    source: str
    score: float
    heat_index: float
    content_score: float | None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Script ---
class Character(BaseModel):
    id: str
    name: str
    appearance: str
    personality: str


class StoryboardFrame(BaseModel):
    frame_id: int
    scene_description: str
    character_ids: list[str]
    dialogue: str
    emotion: str
    camera_angle: str
    duration: float = 3.0


class ScriptOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    version: int
    title: str
    characters: list[Character]
    frames: list[StoryboardFrame]
    style: str | None
    bgm_mood: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Project ---
class ProjectOut(BaseModel):
    id: uuid.UUID
    hotspot_id: uuid.UUID
    status: ProjectStatus
    error_message: str | None
    variant_group: str | None = None
    video_config: dict | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectCreate(BaseModel):
    hotspot_id: uuid.UUID
    video_config: dict | None = None


class BatchProjectCreate(BaseModel):
    hotspot_ids: list[uuid.UUID]


class ABTestCreate(BaseModel):
    hotspot_id: uuid.UUID
    variant_count: int = 2  # 生成几个变体


class ReviewAction(BaseModel):
    action: str  # "approve" or "reject"
    comment: str | None = None


# --- Publish ---
class PublishRequest(BaseModel):
    platform: str  # bilibili/douyin/kuaishou/xiaohongshu


class PublishRecordOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    platform: str
    publish_url: str | None
    status: str
    published_at: datetime | None

    model_config = {"from_attributes": True}


# --- VideoSegment ---
class VideoSegmentOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    frame_index: int
    generator_name: str
    external_task_id: str | None
    status: str
    video_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- FinalVideo ---
class FinalVideoOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    video_url: str
    duration_seconds: float | None
    resolution: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- ProjectDetail (聚合) ---
class ProjectDetail(ProjectOut):
    hotspot_title: str | None = None
    scripts: list[ScriptOut] = []
    video_segments: list[VideoSegmentOut] = []
    final_videos: list[FinalVideoOut] = []
    publish_records: list[PublishRecordOut] = []
