"""Synthetic monitoring, budget alerts and permissions; no real providers or offsite claims."""
import json
from datetime import timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import select, func
from sqlalchemy.orm import sessionmaker
from app import models as m
from app.config import settings
from app.database import Base, _make_engine
from app.operations import record_http, snapshot, notify_owners, backup_check
from app.routers import operations
from test_beta_emergency import env


def test_aggregates_error_slow_counts_and_expires_old_rows(env):
    c,db,actor,_=env
    old=m.OperationalCounter(hour=m.utcnow()-timedelta(days=40),cohort='test',requests=10)
    other=m.OperationalCounter(hour=m.utcnow().replace(minute=0,second=0,microsecond=0),cohort='other',requests=77,errors_5xx=77)
    db.add_all([old,other]);db.commit()
    record_http(db,200,0.1);record_http(db,503,3)
    rows=list(db.scalars(select(m.OperationalCounter)))
    assert len(rows)==2
    item=next(x for x in rows if x.cohort=='test')
    assert (item.requests,item.errors_5xx,item.slow_requests)==(2,1,1)
    value=snapshot(db);check=next(c for c in value['checks'] if c['key']=='api_errors')
    assert check['status']=='critical' and '77' not in check['detail']
    assert actor.email not in json.dumps(value)


def test_owner_alerts_deduplicated_until_state_changes(env,monkeypatch,tmp_path):
    c,db,actor,_=env
    monkeypatch.setattr(settings,'BETA_BACKUP_STATUS_FILE','')
    monkeypatch.setattr(settings,'MEDIA_DIR',str(tmp_path))
    monkeypatch.setattr(settings,'BETA_MIN_FREE_DISK_MB',0)
    first=snapshot(db)
    assert notify_owners(db,first)==1  # missing backup only
    assert notify_owners(db,snapshot(db))==0
    record_http(db,500,0.1)
    assert notify_owners(db,snapshot(db))==1
    assert db.scalar(select(func.count(m.Notification.id)))==2
    db.query(m.OperationalCounter).delete();db.commit()
    assert notify_owners(db,snapshot(db))==1  # recovery
    assert notify_owners(db,snapshot(db))==0


def test_owner_only_operations_endpoint(env):
    c,db,actor,_=env;c.app.include_router(operations.router)
    assert c.get('/api/beta/operations').status_code==200
    assert c.post('/api/beta/operations/check').status_code==200
    actor.is_owner=False;db.commit()
    assert c.get('/api/beta/operations').status_code==403
    assert c.post('/api/beta/operations/check').status_code==403


def test_backup_report_rejects_stale_unencrypted_and_local_as_offsite(env,monkeypatch,tmp_path):
    path=tmp_path/'backup-status.json';monkeypatch.setattr(settings,'BETA_BACKUP_STATUS_FILE',str(path))
    now=m.utcnow();base={'success':True,'verified_at':now.isoformat()+'Z','encrypted':True,'integrity_verified':True,'offsite_verified':False,'scope':'local_drill'}
    path.write_text(json.dumps(base))
    assert backup_check(now)['status']=='warning'
    for change in ({'verified_at':(now-timedelta(days=3)).isoformat()+'Z'},{'encrypted':False},{'verified_at':(now+timedelta(hours=1)).isoformat()+'Z'},{'success':False}):
        path.write_text(json.dumps(base|change));assert backup_check(now)['status']=='critical'
    path.write_text(json.dumps(base|{'offsite_verified':True,'scope':'production'}))
    assert backup_check(now)['status']=='pass'
    path.write_text('{');assert backup_check(now)['status']=='critical'


def test_budget_and_erasure_warnings(env,monkeypatch):
    c,db,actor,_=env
    monkeypatch.setattr(settings,'BETA_LLM_ENABLED',True)
    db.add(m.BetaDailySpend(day=m.utcnow().date(),user_id=0,cohort='test',reserved_kopeks=80))
    db.add(m.DataErasureRequest(id='a'*32,cohort='test',requested_at=m.utcnow()-timedelta(hours=49)))
    db.commit()
    report=snapshot(db);checks={x['key']:x for x in report['checks']}
    assert checks['budget']['status']=='warning' and checks['erasure']['status']=='critical'
    row=db.get(m.BetaDailySpend,(m.utcnow().date(),0,'test'));row.reserved_kopeks=100;db.commit()
    assert next(c for c in snapshot(db)['checks'] if c['key']=='budget')['status']=='critical'


def test_parallel_metrics_are_not_lost(tmp_path,monkeypatch):
    monkeypatch.setattr(settings,'BETA_LOCAL_TEST',True)
    engine=_make_engine('sqlite:///'+str(tmp_path/'counters.db'));Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine)
    def run(i):
        with factory() as db:record_http(db,500 if i%5==0 else 200,0.1)
    with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(run,range(40)))
    with factory() as db:
        row=db.scalar(select(m.OperationalCounter));assert (row.requests,row.errors_5xx)==(40,8)
    engine.dispose()

def test_scoped_monitor_does_not_expose_accounts_or_accept_bad_token(env,monkeypatch):
    c,db,actor,_=env;c.app.include_router(operations.router)
    monkeypatch.setattr(settings,'BETA_MONITOR_TOKEN','synthetic-monitor-'+('a'*40))
    monkeypatch.setattr('app.security.check_rate_limit',lambda *args:None)
    assert c.post('/api/beta/operations/monitor-check').status_code==401
    assert c.post('/api/beta/operations/monitor-check',headers={'Authorization':'Bearer wrong'}).status_code==401
    response=c.post('/api/beta/operations/monitor-check',headers={'Authorization':'Bearer '+settings.BETA_MONITOR_TOKEN})
    assert response.status_code==200,response.text
    assert 'critical_issues' not in response.json() and actor.email not in response.text
    monkeypatch.setattr(settings,'BETA_MONITOR_TOKEN','')
    assert c.post('/api/beta/operations/monitor-check').status_code==503


def test_parallel_alert_polls_emit_one_transition(tmp_path,monkeypatch):
    monkeypatch.setattr(settings,'BETA_LOCAL_TEST',True)
    engine=_make_engine('sqlite:///'+str(tmp_path/'alerts.db'));Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine)
    with factory() as db:
        db.add(m.User(name='Owner',email='ops@example.invalid',password_hash='!',role='admin',
            is_owner=True,beta_cohort='test',referral_code='OPS',invite_code='OPS'));db.commit()
    report={'checked_at':m.utcnow().isoformat()+'Z','checks':[{'key':'disk','label':'Disk','detail':'Synthetic','status':'critical'}]}
    def run(i):
        with factory() as db:return notify_owners(db,report)
    with ThreadPoolExecutor(max_workers=8) as pool:counts=list(pool.map(run,range(20)))
    assert sum(counts)==1
    with factory() as db:assert db.scalar(select(func.count(m.Notification.id)))==1
    engine.dispose()
