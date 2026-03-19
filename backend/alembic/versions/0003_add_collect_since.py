"""add collect_since to channels

Revision ID: 0003
Revises: 0002
Create Date: 2026-03-19 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "channels",
        sa.Column(
            "collect_since",
            sa.DateTime(),
            nullable=True,
            comment="이 시각 이후 업로드된 영상만 수집",
        ),
    )


def downgrade() -> None:
    op.drop_column("channels", "collect_since")
