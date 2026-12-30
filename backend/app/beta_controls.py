"""Persistent emergency stops, isolated by cohort. This never grants a release."""
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app import models as m

FIELDS = ('invitations_paused', 'external_calls_paused')


def controls_key() -> str:
    from app.beta import cohort
    return 'beta_controls:' + cohort()


def read_controls(db: Session) -> dict:
    row = db.get(m.PlatformSetting, controls_key())
    if row is None:
        return dict.fromkeys(FIELDS, False) | {'invalid_state': False}
    value = row.value
    if not isinstance(value, dict) or any(type(value.get(k)) is not bool for k in FIELDS):
        # Corrupt settings are not permission to spend money or admit new members.
        return dict.fromkeys(FIELDS, True) | {'invalid_state': True}
    return {k: value[k] for k in FIELDS} | {'invalid_state': False}


def require_invitations_open(db: Session) -> None:
    from app.operations import critical_issues
    if critical_issues(db):
        raise HTTPException(503, 'Critical beta issues have not passed retesting. New admissions are blocked.')
    if read_controls(db)['invitations_paused']:
        raise HTTPException(503, 'Invitations are temporarily paused by the owner.')


def require_external_calls_open(db: Session) -> None:
    if read_controls(db)['external_calls_paused']:
        raise HTTPException(503, 'External services are temporarily paused. Text and local features remain available.')
