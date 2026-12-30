"""Server-owned exam drafts, version pinning and optimistic concurrency."""
from alembic import op
import sqlalchemy as sa
revision = "0007_exam_resume"
down_revision = "0006_beta_password_reset"
branch_labels = None
depends_on = None


def upgrade():
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("mock_exams")}
    columns = [
        sa.Column("mode", sa.String(12), nullable=False, server_default="quick"),
        sa.Column("answer_draft", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("draft_revision", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("issued_snapshots", sa.JSON(), nullable=False, server_default="[]"),
    ]
    for column in columns:
        if column.name not in existing:
            op.add_column("mock_exams", column)


def downgrade():
    raise RuntimeError("Restore a verified pre-upgrade backup; never discard exam drafts implicitly.")
