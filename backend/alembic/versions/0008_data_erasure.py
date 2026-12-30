"""Explicit, auditable application-data erasure requests."""
from alembic import op
from app.models import DataErasureRequest
revision = "0008_data_erasure"
down_revision = "0007_exam_resume"
branch_labels = None
depends_on = None

def upgrade():
    DataErasureRequest.__table__.create(op.get_bind(), checkfirst=True)

def downgrade():
    raise RuntimeError("Restore a verified backup and replay the independent erasure ledger.")
