"""Run from backend: python -m app.beta_cli create-owner EMAIL (password via TTY)."""
import argparse
import getpass
from sqlalchemy import select
from app import models as m
from app.beta import cohort, make_family_code, normalize_email, validate_beta_settings
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.main import _apply_schema_migrations
from app.security import hash_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['create-owner', 'rotate-owner-password'])
    parser.add_argument('email')
    args = parser.parse_args()
    if not settings.BETA_MODE:
        parser.error('BETA_MODE must be true')
    validate_beta_settings()
    email = normalize_email(args.email)
    password = getpass.getpass('Password (minimum 12 characters): ')
    if len(password) < 12 or password != getpass.getpass('Repeat password: '):
        parser.error('Passwords do not match or are too short')
    Base.metadata.create_all(engine)
    _apply_schema_migrations(engine)
    with SessionLocal() as db:
        existing = db.scalar(select(m.User).where(m.User.email == email))
        if args.command == 'create-owner':
            if existing or db.scalar(select(m.User.id).where(m.User.is_owner.is_(True), m.User.beta_cohort == cohort())):
                parser.error('Owner already exists or email is in use')
            db.add(m.User(name='Владелец', email=email, password_hash=hash_password(password), role='admin',
                is_owner=True, beta_cohort=cohort(), age_category='adult_18_plus', grade=None, consent_pdn=True,
                offer_accepted=True, docs_accepted_version=settings.LEGAL_DOCS_VERSION, parent_stats_enabled=False,
                referral_code=make_family_code(), invite_code=make_family_code()))
        else:
            if not existing or not existing.is_owner or existing.beta_cohort != cohort():
                parser.error('Owner not found')
            existing.password_hash = hash_password(password)
            existing.session_version += 1
        db.commit()
    print('Owner credentials updated. No default password is installed.')


if __name__ == '__main__':
    main()
