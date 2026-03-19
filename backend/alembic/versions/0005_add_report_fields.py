"""add report fields

Revision ID: 0005
Revises: 0004
Create Date: 2026-03-19 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("videos", sa.Column("storyboard_json", sa.Text(), nullable=True,
                                      comment="스토리보드 스프라이트 메타데이터 (JSON)"))
    op.add_column("summaries", sa.Column("report_summary", sa.Text(), nullable=True,
                                         comment="보고서 형식 상세 요약"))
    op.add_column("scenes", sa.Column("key_quote", sa.Text(), nullable=True,
                                      comment="해당 구간 핵심 문장/인용"))


def downgrade() -> None:
    op.drop_column("scenes", "key_quote")
    op.drop_column("summaries", "report_summary")
    op.drop_column("videos", "storyboard_json")
