"""Owner-only operational status and internal alert delivery."""
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.routers.beta import owner
from app.operations import snapshot, notify_owners
router=APIRouter(prefix='/api/beta/operations',tags=['operations'])

@router.get('')
def get_operations(actor:User=Depends(owner),db:Session=Depends(get_db)):
    return snapshot(db)

@router.post('/check')
def check_operations(actor:User=Depends(owner),db:Session=Depends(get_db)):
    report=snapshot(db);report['notifications_created']=notify_owners(db,report)
    return report


@router.post('/monitor-check')
def scoped_monitor_check(authorization: str = Header(default=''), db: Session=Depends(get_db)):
    from app.config import settings
    from app.security import check_rate_limit
    import secrets
    import hashlib
    if not settings.BETA_MODE:
        raise HTTPException(404, "Недоступно.")
    expected = settings.BETA_MONITOR_TOKEN
    if len(expected) < 32:
        raise HTTPException(503, "Независимый мониторинг не настроен.")
    scheme, _, supplied = authorization.partition(' ')
    if scheme.lower() != 'bearer' or not secrets.compare_digest(supplied.encode(), expected.encode()):
        raise HTTPException(401, "Недействительный ключ мониторинга.")
    check_rate_limit('beta_monitor:' + hashlib.sha256(expected.encode()).hexdigest()[:16], 30, 60)
    report = snapshot(db)
    sent = notify_owners(db, report)
    # No account data, ticket identifiers, reset codes, chats or permission to
    # change the release gate. This secret is not accepted as a user JWT.
    return {key: report[key] for key in ('ok','checked_at','cohort','synthetic_only','checks','cost_basis')} | {'notifications_created':sent}
