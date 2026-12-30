"""No-PII beta monitoring. An external watchdog is still required for total outages."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app import models as m
from app.beta import cohort
from app.config import settings


def critical_issues(db: Session) -> list[dict]:
    rows = db.scalars(select(m.Lead).where(m.Lead.kind == 'beta_feedback',
        m.Lead.meta['cohort'].as_string() == cohort(), m.Lead.status != 'verified'))
    return [{'id':r.id, 'ticket_number':r.ticket_number, 'status':r.status}
            for r in rows if (r.meta or {}).get('triage',{}).get('priority') == 'critical']


def record_http(db: Session, status_code: int, elapsed_seconds: float) -> None:
    dialect = db.get_bind().dialect.name
    if dialect == 'sqlite':
        from sqlalchemy.dialects.sqlite import insert
    elif dialect == 'postgresql':
        from sqlalchemy.dialects.postgresql import insert
    else:
        raise RuntimeError('Operational counters require SQLite or PostgreSQL.')
    now = m.utcnow()
    model = m.OperationalCounter
    stmt = insert(model).values(hour=now.replace(minute=0,second=0,microsecond=0),cohort=cohort(),
        requests=1,errors_5xx=int(status_code>=500),slow_requests=int(elapsed_seconds>=2))
    db.execute(stmt.on_conflict_do_update(index_elements=['hour','cohort'],set_={
        'requests':model.requests+1,'errors_5xx':model.errors_5xx+int(status_code>=500),
        'slow_requests':model.slow_requests+int(elapsed_seconds>=2)}))
    db.execute(delete(model).where(model.hour < now - timedelta(days=max(1,min(30,settings.BETA_LOG_RETENTION_DAYS)))))
    db.commit()


def backup_check(now: datetime) -> dict:
    base={'key':'backup','label':'Резервная копия','status':'warning','detail':'Нет подтверждённого отчёта резервного копирования.'}
    if not settings.BETA_BACKUP_STATUS_FILE:
        return base
    try:
        path=Path(settings.BETA_BACKUP_STATUS_FILE)
        if path.is_symlink() or path.stat().st_size>65536:
            raise ValueError('unsafe_status')
        value=json.loads(path.read_text())
        stamp=datetime.fromisoformat(value['verified_at'].replace('Z','+00:00'))
        if stamp.tzinfo is None:
            raise ValueError('timezone_required')
        age=(now.replace(tzinfo=timezone.utc)-stamp.astimezone(timezone.utc)).total_seconds()/3600
        if age<0 or age>settings.BETA_BACKUP_MAX_AGE_HOURS or value.get('success') is not True:
            return base | {'status':'critical','detail':'Копия устарела, имеет будущую дату или проверка завершилась ошибкой.'}
        if value.get('encrypted') is not True or value.get('integrity_verified') is not True:
            return base | {'status':'critical','detail':'Нет подтверждения шифрования и целостности.'}
        if value.get('offsite_verified') is not True or value.get('scope')!='production':
            return base | {'detail':f'Проверена локальная учебная копия ({age:.1f} ч). Независимое внешнее хранение не подтверждено.'}
        return base | {'status':'pass','detail':f'Отчёт оператора: зашифрованная проверенная внешняя копия, возраст {age:.1f} ч.'}
    except (OSError,ValueError,TypeError,KeyError):
        return base | {'status':'critical','detail':'Отчёт копирования отсутствует или некорректен.'}


def snapshot(db: Session) -> dict:
    now=m.utcnow();checks=[]
    checks.append({'key':'database','label':'База данных','status':'pass' if db.scalar(select(1))==1 else 'critical','detail':'Проверка подключения выполнена.'})
    counts=db.execute(select(func.coalesce(func.sum(m.OperationalCounter.requests),0),
        func.coalesce(func.sum(m.OperationalCounter.errors_5xx),0),func.coalesce(func.sum(m.OperationalCounter.slow_requests),0))
        .where(m.OperationalCounter.cohort==cohort(),m.OperationalCounter.hour>=now.replace(minute=0,second=0,microsecond=0)-timedelta(hours=1))).one()
    checks.append({'key':'api_errors','label':'API: текущий и предыдущий час UTC',
        'status':'critical' if counts[1] else ('warning' if counts[2] else 'pass'),
        'detail':f'Запросы: {counts[0]}; ошибки 5xx: {counts[1]}; дольше 2 с: {counts[2]}.'})
    path=Path(settings.MEDIA_DIR)
    while not path.exists() and path!=path.parent:path=path.parent
    try:
        free=shutil.disk_usage(path).free//(1024*1024)
        checks.append({'key':'disk','label':'Свободное место (медиа)',
            'status':'critical' if free<settings.BETA_MIN_FREE_DISK_MB else 'pass',
            'detail':f'{free} МиБ; порог {settings.BETA_MIN_FREE_DISK_MB} МиБ.'})
    except OSError:
        checks.append({'key':'disk','label':'Свободное место','status':'critical','detail':'Не удалось проверить хранилище.'})
    checks.append(backup_check(now))
    spent=db.scalar(select(m.BetaDailySpend.reserved_kopeks).where(m.BetaDailySpend.day==now.date(),m.BetaDailySpend.user_id==0,m.BetaDailySpend.cohort==cohort())) or 0
    limit=settings.BETA_DAILY_LIMIT_KOPEKS
    enabled=settings.BETA_LLM_ENABLED or settings.BETA_TTS_ENABLED
    budget_status='disabled' if not enabled else ('critical' if limit<=0 or spent>=limit else 'warning' if spent*5>=limit*4 else 'pass')
    checks.append({'key':'budget','label':'Бюджет внешних вызовов','status':budget_status,
        'detail':f'Зарезервировано {spent} коп.; лимит {limit} коп. Это верхняя оценка, не счёт провайдера.'})
    pending=list(db.scalars(select(m.DataErasureRequest).where(m.DataErasureRequest.cohort==cohort(),m.DataErasureRequest.state!='completed')))
    checks.append({'key':'erasure','label':'Удаление данных','status':'critical' if any(r.error_code or r.requested_at<now-timedelta(hours=48) for r in pending) else 'warning' if pending else 'pass',
        'detail':f'Не завершено запросов: {len(pending)}. Технический порог ожидания: 48 часов, не правовой срок.'})
    issues=critical_issues(db)
    checks.append({'key':'critical_issues','label':'Критические обращения','status':'critical' if issues else 'pass',
        'detail':f'Без подтверждённой перепроверки: {len(issues)}. Новые приглашения заблокированы при наличии таких обращений.'})
    return {'ok':all(c['status'] in {'pass','disabled'} for c in checks),'checked_at':now.isoformat()+'Z',
            'cohort':cohort(),'synthetic_only':settings.BETA_LOCAL_TEST,'checks':checks,'critical_issues':issues,
            'external_watchdog_required':True,'cost_basis':'reserved_upper_bound_kopeks'}


def notify_owners(db: Session, report: dict) -> int:
    """Atomic state transitions: concurrent polls cannot duplicate the same alert."""
    from sqlalchemy import update, or_
    if db.get_bind().dialect.name == 'postgresql':
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    sent = 0
    prefix = 'operations:' + cohort() + ':'
    owners = list(db.scalars(select(m.User).where(m.User.is_owner.is_(True),
        m.User.role == 'admin', m.User.is_active.is_(True), m.User.beta_cohort == cohort())))
    for check in report['checks']:
        key = prefix + check['key']
        state = check['status']
        value = {'status':state, 'changed_at':report['checked_at']}
        changed = db.execute(update(m.PlatformSetting).where(m.PlatformSetting.key == key,
            m.PlatformSetting.value['status'].as_string() != state,
            or_(m.PlatformSetting.value['changed_at'].as_string().is_(None),
                m.PlatformSetting.value['changed_at'].as_string() <= report['checked_at']))
            .values(value=value, updated_at=m.utcnow()).execution_options(synchronize_session=False)).rowcount
        if not changed:
            inserted = db.execute(insert(m.PlatformSetting).values(key=key,value=value)
                .on_conflict_do_nothing(index_elements=['key'])).rowcount
            if not inserted:
                continue
        if state in {'critical','warning'} or changed:
            for owner in owners:
                db.add(m.Notification(user_id=owner.id,kind='system',title='Бета: '+check['label'],
                    body=check['status']+' — '+check['detail'],action_tab='beta-admin',
                    dedup_key=hashlib.sha256((key+state+report['checked_at']).encode()).hexdigest()))
                sent += 1
    db.commit()
    db.expire_all()
    return sent
