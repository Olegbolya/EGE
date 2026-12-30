"""One-use, owner-verified password recovery for the closed beta."""
from alembic import op
from app.models import BetaPasswordReset
revision = '0006_beta_password_reset'
down_revision = '0005_closed_beta'
branch_labels = None
depends_on = None


def upgrade():
    BetaPasswordReset.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    raise RuntimeError('Restore a verified backup instead of deleting security audit data.')
