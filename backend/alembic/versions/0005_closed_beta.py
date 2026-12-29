"""Add closed-beta invitations, consent requests, session revocation and spend counters."""
from alembic import op
import sqlalchemy as sa
from app.models import BetaInvitation, BetaFamilyRequest, BetaDailySpend

revision = '0005_closed_beta'
down_revision = '0004_bookmarks'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    cols = {c['name'] for c in sa.inspect(bind).get_columns('users')}
    for col in (
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('session_version', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_owner', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('beta_cohort', sa.String(12)),
        sa.Column('beta_access_until', sa.DateTime()),
        sa.Column('beta_guardian_email', sa.String(255)),
    ):
        if col.name not in cols:
            op.add_column('users', col)
    if 'child_id' not in {c['name'] for c in sa.inspect(bind).get_columns('notifications')}:
        # SQLite ALTER TABLE supports a nullable REFERENCES column directly.
        op.execute('ALTER TABLE notifications ADD COLUMN child_id INTEGER REFERENCES users(id) ON DELETE CASCADE')
    for model in (BetaInvitation, BetaFamilyRequest, BetaDailySpend):
        model.__table__.create(bind, checkfirst=True)


def downgrade():
    # Retain consent/audit and account security data; rollback via verified backup.
    raise RuntimeError('Closed beta migration is intentionally non-destructive; restore a verified backup for rollback.')
