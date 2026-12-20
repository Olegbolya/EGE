"""Add route_prefs JSON column to users for Personal Route preferences

Revision ID: 0003_user_route_prefs
Revises: 0002_rate_limit_events
Create Date: 2026-12-20 19:35:00.000000

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003_user_route_prefs"
down_revision: str | None = "0002_rate_limit_events"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    cols = {c["name"] for c in inspector.get_columns("users")}
    if "route_prefs" not in cols:
        op.add_column("users", sa.Column("route_prefs", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    cols = {c["name"] for c in inspector.get_columns("users")}
    if "route_prefs" in cols:
        with op.batch_alter_table("users") as batch_op:
            batch_op.drop_column("route_prefs")
