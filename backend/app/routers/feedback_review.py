"""Version-aware, cohort-scoped triage for beta feedback."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import models as m
from app.beta import cohort
from app.config import settings
from app.content_governance import log_audit_event
from app.database import get_db
from app.security import require_admin, anonymize_text

router=APIRouter(prefix='/api/admin/feedback', tags=['feedback-review'])
TRANSITIONS={'new':{'in_progress'},'in_progress':{'fixed'},'fixed':{'verified','in_progress'},'verified':{'in_progress'}}


class ReviewIn(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    status: Literal['in_progress','fixed','verified']
    reason: str=Field(min_length=3,max_length=1000)
    priority: Literal['critical','high','normal','low'] | None=None
    assignee_id: int | None=Field(default=None,ge=1)
    reproduction_steps: str | None=Field(default=None,min_length=3,max_length=2000)
    fix_ref: str | None=Field(default=None,min_length=3,max_length=255)
    verification: str | None=Field(default=None,min_length=3,max_length=1000)


@router.patch('/{ticket_id}')
def review_feedback(ticket_id: int, form: ReviewIn, actor: m.User=Depends(require_admin), db: Session=Depends(get_db)):
    if not settings.BETA_MODE:
        raise HTTPException(404,'Beta feedback is unavailable outside closed beta.')
    row=db.scalar(select(m.Lead).where(m.Lead.id==ticket_id,m.Lead.kind=='beta_feedback',
        m.Lead.meta['cohort'].as_string()==cohort()).with_for_update())
    if not row:
        raise HTTPException(404,'Feedback ticket not found in this cohort.')
    old=row.status
    if form.status not in TRANSITIONS.get(old,set()):
        raise HTTPException(409,'Use new -> in_progress -> fixed -> verified; fixed/verified may reopen to in_progress.')
    previous=(row.meta or {}).get('triage',{})
    priority=form.priority or previous.get('priority') or 'normal'
    if previous.get('priority')=='critical' and priority!='critical':
        raise HTTPException(409,'Critical priority cannot be silently downgraded. Fix and verify the issue.')
    assignee_id=form.assignee_id or previous.get('assignee_id') or actor.id
    assignee=db.get(m.User,assignee_id)
    if not assignee or not assignee.is_active or assignee.role!='admin' or assignee.beta_cohort!=cohort():
        raise HTTPException(422,'Assignee must be an active administrator in this cohort.')
    steps=form.reproduction_steps or previous.get('reproduction_steps')
    if not steps:
        raise HTTPException(422,'Record reproducible steps before starting or resolving the issue.')

    if form.status=='fixed' and not form.fix_ref:
        raise HTTPException(422,'A source revision or fix reference is required.')
    if form.status=='verified' and not form.verification:
        raise HTTPException(422,'Describe the independent repeat check and its result.')
    clean=lambda text: anonymize_text(text) if text else None
    action={'status':form.status,'priority':priority,'assignee_id':assignee_id,'reproduction_steps':clean(steps),'actor_id':actor.id,'at_utc':m.utcnow().isoformat()+'Z',
        'reason':clean(form.reason),'fix_ref':clean(form.fix_ref) or previous.get('fix_ref'),
        'verification':clean(form.verification) if form.status=='verified' else None}
    # Copy JSON objects so SQLAlchemy observes the change. Original learning context is immutable here.
    meta=dict(row.meta or {})
    history=list(meta.get('triage_history',[]))
    history.append(action)
    meta.update(triage=action,triage_history=history[-100:])
    row.meta=meta;row.status=form.status
    log_audit_event(db,actor_id=actor.id,object_type='beta_feedback',object_id=str(row.id),
        old_status=old,new_status=row.status,reason=action['reason'],meta=action)
    db.commit()
    return {'ok':True,'ticket_number':row.ticket_number,'status':row.status,'meta':row.meta}
