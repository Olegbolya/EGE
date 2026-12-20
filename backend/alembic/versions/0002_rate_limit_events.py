"""Add persistent rate_limit_events table for multi-worker rate limiting

Revision ID: 0002_rate_limit_events
Revises: 0001_initial_baseline
Create Date: 2026-12-20 19:20:00.000000

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_rate_limit_events"
down_revision: str | None = "0001_initial_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "rate_limit_events" not in inspector.get_table_names():
        op.create_table(
            "rate_limit_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("bucket", sa.String(length=120), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )
        op.create_index(
            "ix_rate_limit_bucket_created",
            "rate_limit_events",
            ["bucket", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "rate_limit_events" in inspector.get_table_names():
        indexes = {idx["name"] for idx in inspector.get_indexes("rate_limit_events")}
        if "ix_rate_limit_bucket_created" in indexes:
            op.drop_index("ix_rate_limit_bucket_created", table_name="rate_limit_events")
        op.drop_table("rate_limit_events")
