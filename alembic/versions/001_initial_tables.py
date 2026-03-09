"""initial tables

Revision ID: 001
Revises:
Create Date: 2026-03-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "hotspots",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("source_url", sa.String(1000)),
        sa.Column("heat_index", sa.Float(), default=0),
        sa.Column("cross_platform_count", sa.Integer(), default=1),
        sa.Column("content_score", sa.Float()),
        sa.Column("score", sa.Float(), default=0),
        sa.Column("simhash", sa.String(64)),
        sa.Column("raw_data", JSONB()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("hotspot_id", sa.Uuid(), sa.ForeignKey("hotspots.id"), nullable=False),
        sa.Column("status", sa.String(50), default="hotspot_detected"),
        sa.Column("error_message", sa.Text()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "scripts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("version", sa.Integer(), default=1),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("characters", JSONB(), nullable=False),
        sa.Column("frames", JSONB(), nullable=False),
        sa.Column("style", sa.String(100)),
        sa.Column("bgm_mood", sa.String(100)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "video_segments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("frame_index", sa.Integer(), nullable=False),
        sa.Column("generator_name", sa.String(50), nullable=False),
        sa.Column("external_task_id", sa.String(200)),
        sa.Column("status", sa.String(50), default="pending"),
        sa.Column("video_url", sa.String(1000)),
        sa.Column("reference_image_url", sa.String(1000)),
        sa.Column("extra_data", JSONB()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "final_videos",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("video_url", sa.String(1000), nullable=False),
        sa.Column("duration_seconds", sa.Float()),
        sa.Column("resolution", sa.String(20)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "publish_records",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("platform", sa.String(50), nullable=False),
        sa.Column("platform_video_id", sa.String(200)),
        sa.Column("publish_url", sa.String(1000)),
        sa.Column("title", sa.String(500)),
        sa.Column("status", sa.String(50), default="pending"),
        sa.Column("stats", JSONB()),
        sa.Column("published_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    # 索引
    op.create_index("ix_hotspots_score", "hotspots", ["score"])
    op.create_index("ix_hotspots_simhash", "hotspots", ["simhash"])
    op.create_index("ix_projects_status", "projects", ["status"])
    op.create_index("ix_projects_hotspot_id", "projects", ["hotspot_id"])


def downgrade() -> None:
    op.drop_table("publish_records")
    op.drop_table("final_videos")
    op.drop_table("video_segments")
    op.drop_table("scripts")
    op.drop_table("projects")
    op.drop_table("hotspots")
