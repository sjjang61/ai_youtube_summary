"""add channels table

Revision ID: 0002
Revises: 0001
Create Date: 2026-03-19 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "channels",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("channel_id", sa.String(64), nullable=False, comment="YouTube channel ID"),
        sa.Column("url", sa.String(512), nullable=False),
        sa.Column("name", sa.String(256), nullable=True),
        sa.Column("thumbnail", sa.String(512), nullable=True),
        sa.Column(
            "check_interval_minutes",
            sa.Integer(),
            nullable=False,
            server_default="60",
            comment="체크 주기 (분)",
        ),
        sa.Column("next_check_at", sa.DateTime(), nullable=True, comment="다음 체크 예정 시각"),
        sa.Column("last_checked_at", sa.DateTime(), nullable=True, comment="마지막 체크 시각"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("channel_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )


def downgrade() -> None:
    op.drop_table("channels")
