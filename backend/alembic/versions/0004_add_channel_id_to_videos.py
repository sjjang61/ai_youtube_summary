"""add channel_id to videos

Revision ID: 0004
Revises: 0003
Create Date: 2026-03-19 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "videos",
        sa.Column(
            "channel_id",
            sa.String(64),
            nullable=True,
            comment="YouTube channel_id",
        ),
    )
    op.create_index("ix_videos_channel_id", "videos", ["channel_id"])


def downgrade() -> None:
    op.drop_index("ix_videos_channel_id", "videos")
    op.drop_column("videos", "channel_id")
