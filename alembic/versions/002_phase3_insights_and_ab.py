"""phase3: content insights table + project variant_group

Revision ID: 002
Revises: 001
Create Date: 2026-03-06
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("projects", sa.Column("variant_group", sa.String(100)))

    op.create_table(
        "content_insights",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("dimension", sa.String(50), nullable=False),
        sa.Column("dimension_value", sa.String(200), nullable=False),
        sa.Column("sample_count", sa.Integer(), default=0),
        sa.Column("avg_views", sa.Float(), default=0),
        sa.Column("avg_likes", sa.Float(), default=0),
        sa.Column("avg_comments", sa.Float(), default=0),
        sa.Column("avg_shares", sa.Float(), default=0),
        sa.Column("effectiveness_score", sa.Float(), default=0),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_content_insights_dim", "content_insights", ["dimension", "dimension_value"], unique=True)
    op.create_index("ix_projects_variant_group", "projects", ["variant_group"])


def downgrade() -> None:
    op.drop_table("content_insights")
    op.drop_column("projects", "variant_group")
