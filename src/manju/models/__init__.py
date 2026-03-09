import datetime as dt
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Hotspot(Base):
    __tablename__ = "hotspots"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(500))
    source: Mapped[str] = mapped_column(String(50))  # weibo/douyin/baidu/zhihu
    source_url: Mapped[str | None] = mapped_column(String(1000))
    heat_index: Mapped[float] = mapped_column(Float, default=0)
    cross_platform_count: Mapped[int] = mapped_column(Integer, default=1)
    content_score: Mapped[float | None] = mapped_column(Float)  # LLM suitability score
    score: Mapped[float] = mapped_column(Float, default=0)  # composite score
    simhash: Mapped[str | None] = mapped_column(String(64))
    raw_data: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    projects: Mapped[list["Project"]] = relationship(back_populates="hotspot")


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    hotspot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hotspots.id"))
    status: Mapped[str] = mapped_column(String(50), default="hotspot_detected")
    error_message: Mapped[str | None] = mapped_column(Text)
    variant_group: Mapped[str | None] = mapped_column(String(100))  # A/B测试分组标识
    video_config: Mapped[dict | None] = mapped_column(JSONB)  # 视频生成参数
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    hotspot: Mapped["Hotspot"] = relationship(back_populates="projects")
    scripts: Mapped[list["Script"]] = relationship(back_populates="project")
    video_segments: Mapped[list["VideoSegment"]] = relationship(back_populates="project")
    final_videos: Mapped[list["FinalVideo"]] = relationship(back_populates="project")
    publish_records: Mapped[list["PublishRecord"]] = relationship(back_populates="project")


class Script(Base):
    __tablename__ = "scripts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"))
    version: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(200))
    characters: Mapped[dict] = mapped_column(JSONB)  # list of Character
    frames: Mapped[dict] = mapped_column(JSONB)  # list of StoryboardFrame
    style: Mapped[str | None] = mapped_column(String(100))
    bgm_mood: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="scripts")


class VideoSegment(Base):
    __tablename__ = "video_segments"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"))
    frame_index: Mapped[int] = mapped_column(Integer)
    generator_name: Mapped[str] = mapped_column(String(50))  # kling/runway/etc
    external_task_id: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(50), default="pending")
    video_url: Mapped[str | None] = mapped_column(String(1000))
    reference_image_url: Mapped[str | None] = mapped_column(String(1000))
    extra_data: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="video_segments")


class FinalVideo(Base):
    __tablename__ = "final_videos"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"))
    video_url: Mapped[str] = mapped_column(String(1000))
    duration_seconds: Mapped[float | None] = mapped_column(Float)
    resolution: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="final_videos")


class PublishRecord(Base):
    __tablename__ = "publish_records"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"))
    platform: Mapped[str] = mapped_column(String(50))  # bilibili/douyin/kuaishou/xiaohongshu
    platform_video_id: Mapped[str | None] = mapped_column(String(200))
    publish_url: Mapped[str | None] = mapped_column(String(1000))
    title: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(50), default="pending")
    stats: Mapped[dict | None] = mapped_column(JSONB)  # views, likes, etc
    published_at: Mapped[dt.datetime | None] = mapped_column(DateTime)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="publish_records")


class ContentInsight(Base):
    """内容效果洞察 — 记录哪类热点/风格/画风效果最好，用于反馈闭环。"""
    __tablename__ = "content_insights"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dimension: Mapped[str] = mapped_column(String(50))  # source/style/bgm_mood/platform
    dimension_value: Mapped[str] = mapped_column(String(200))
    sample_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_views: Mapped[float] = mapped_column(Float, default=0)
    avg_likes: Mapped[float] = mapped_column(Float, default=0)
    avg_comments: Mapped[float] = mapped_column(Float, default=0)
    avg_shares: Mapped[float] = mapped_column(Float, default=0)
    effectiveness_score: Mapped[float] = mapped_column(Float, default=0)  # 综合效果评分
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
