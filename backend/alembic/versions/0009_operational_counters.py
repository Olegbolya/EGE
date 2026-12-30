"""Anonymous operational health counters.
Revision ID: 0009_operational_counters
Revises: 0008_data_erasure
"""
from alembic import op
from app.models import OperationalCounter
revision = '0009_operational_counters'
down_revision = '0008_data_erasure'
branch_labels = None
depends_on = None

def upgrade():
    OperationalCounter.__table__.create(op.get_bind(), checkfirst=True)

def downgrade():
    raise RuntimeError('Restore a verified pre-update snapshot; destructive downgrade is disabled.')
