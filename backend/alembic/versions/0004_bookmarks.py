"""Add bookmarks table for personal notes and saved tasks

Revision ID: 0004_bookmarks
Revises: 0003_user_route_prefs
Create Date: 2026-12-20 21:40:00.000000

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004_bookmarks"
down_revision: str | None = "0003_user_route_prefs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "bookmarks" not in inspector.get_table_names():
        op.create_table(
            "bookmarks",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("kind", sa.String(length=20), nullable=False),
            sa.Column("ref_id", sa.String(length=64), nullable=False),
            sa.Column("topic_id", sa.String(length=40), nullable=True),
            sa.Column("title", sa.String(length=200), nullable=False, server_default=""),
            sa.Column("note", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("user_id", "kind", "ref_id", name="uq_user_bookmark"),
        )
        op.create_index("ix_bookmarks_user_id", "bookmarks", ["user_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "bookmarks" in inspector.get_table_names():
        op.drop_index("ix_bookmarks_user_id", table_name="bookmarks")
        op.drop_table("bookmarks")
