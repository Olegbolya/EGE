"""Typed upper-bound reservations, never provider invoices."""
from alembic import op
import sqlalchemy as sa
revision = '0010_cost_categories'
down_revision = '0009_operational_counters'
branch_labels = None
depends_on = None

def upgrade():
    existing = {c['name'] for c in sa.inspect(op.get_bind()).get_columns('beta_daily_spend')}
    for name in ['llm_reserved_kopeks', 'tts_reserved_kopeks', 'llm_calls', 'tts_calls']:
        if name not in existing:
            op.add_column('beta_daily_spend', sa.Column(name, sa.Integer(), nullable=False, server_default='0'))

def downgrade():
    raise RuntimeError('Restore a verified pre-update snapshot; destructive downgrade is disabled.')
