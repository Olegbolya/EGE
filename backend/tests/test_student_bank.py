from collections import Counter
from itertools import product
from math import comb
from fractions import Fraction

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import check_bank, skill_bank
from app.config import settings
from app.content_governance import is_task_publishable
from app.database import Base
from app.helpers import _ensure_test_tasks, evaluate_task_answer
from app.models import Task, Topic
from app.seed import TOPICS_SEED
from app.content_migration_p33 import detect_legacy_cat_d


def answers(n):
    k=n%3+2
    z=range(1,151)
    m=7*n+2
    conv=lambda x:int(bin(x)+'01',2)
    word='АБА'*n
    vals=[1,1]
    for j in range(2,n+2):
        vals.append(vals[-1]+vals[-2])
    bits='00011'*n
    address='https://study.example/'+'a'*n+'/index.html'
    fields=[i for i in range(-n+1,n+3)]
    p=Fraction(n,10)
    return {
        "math":[(n+(n+2),n+2,sum(i*i for i in [n,n+2])),
                (-3*n*n,-n,n**3-3*n**3),(n,3**n//9,2*n),
                (5*n+5*n+6*n,4*n,6*n*4*n//2),
                ((1-p)*100,p*p*100,200*p*(1-p)),
                (3*4*n,2*(3*4+4*n+3*n),3**2+4**2+n**2),
                (4*n,4*n,(9-16)*n),(5*n,4*n-2*3,(3*n-4)**2+(4*n+3)**2),
                (12*n,12*n+18*n,30*n*60//12-120*n),
                (n*4**2,n*(8**2-4**2),next(i for i in z if n*i*i==n*n*n*16)),
                (n+2,n+2+n,sum((x-n-2)**2<n*n for x in z)),
                (n,2*n-1,sum(range(1,2*n,2))),
                (10*n,100*n*121//100,121*n-120*n),
                (-k,1-k,max(i for i in z if i+k<n*n))],
        "oge-math":[(20*n//4,15*n-5*n,next(i for i in z if 5*(5*n+i)==2*(20*n+i))),
                    (2*(n+k),n,(n+k)**2-n*n),(90-2*n,90-4*n,180-(180-45-n)),
                    (4*n,sum(n*2**j for j in range(4)),next(n*2**j for j in range(8) if n*2**j>50)),
                    (2*n,100-10*n,next(i for i in range(40) if (n+i)*5==4*(10+i))),
                    (min(fields),len(fields),sum(fields)),
                    (-2*n,n+2,sum(0<n*j-2*n<=30 for j in z)),
                    (n,2*n*n,abs((2*n+1)*(n-1)-2*n*n)),
                    (2*(n+n+2),n*(n+2),len(list(product(range(1,n),range(1,n+2))))),
                    (4*5*n,4*n,6*n*8*n//2),
                    (2*n,100*n+300*n,400*n//100-2*n),(-n,-n,n+n*n)],
        "inf":[(len(range(1,n+2)),len(range(1,n+2,2)),sum(range(1,n+2,2))),
               (int(f"{n+1:o}4",8),bin((n+1)*8+4).count("1"),((n+1)*8+4)>>2),
               (2**(n-1),2**(n-2),comb(n,2)),(8192*n//1024,8192*n*2//1024,8192*n*4//1024),
               (n+1,n,vals[-1]),(n+1,2+4*(n-1)+2,2**n),
               (4*n-2,2*n,len(range(3,4*n+1,3))),
               tuple(sum(len(set(w))==u or u==0 for w in product(range(n),repeat=3)) for u in (0,3,2)),
               (3*n,n,sum((j%4==0) != (j%6==0) for j in range(1,12*n+1))),
               (2**n,2**n//4,2**n//8),
               (conv(m),conv(conv(m)),conv(conv(conv(m)))-conv(m)),
               (2**n,len([i for i in range(1,3*2**n+1) if 3*2**n%i==0]),sum(i for i in range(1,3*2**n+1) if 3*2**n%i==0)),
               (len(word),word.count('АА'),sum(a==b for a,b in zip(word,word[2:]))),
               (sum(range(n+1)),sum(range(n+1,2*n+1)),sum(sum(range(i+1))%2==0 for i in range(1,2*n+1)))],
        "oge-inf":[(16*n,32*n,32*n-14*n),(n,2*n,sum(not(n<i<=3*n) for i in range(2,4*n+1,2))),
                   (n+6,next(j for j in z if n+3*j>=5*n),next(n+3*j for j in z if n+3*j>5*n)),
                   (n+2,n*k,(n*k+2)*3),((n+3)*2,(2*n+3)*2,(n+3)*4+3-n),
                   (n,len(address.split(".example")[1]),len(address)),
                   (6*n-2*n,6*n+5*n-2*n,10*n-9*n),
                   (len(bits),len('МИР'*n),('МИР'*n).count('РМ')),
                   (20*n,n*len(range(1,10)),n*len(set(range(10,20))-{15})),
                   (n+(n+2)+(n+4),2*(n+2),2*n+n+n+2),
                   (n,sum(range(3,3*n+1,3)),sum((i%3==0)!=(i%2==0) for i in range(1,3*n+1))),
                   (n-1,n*n-(n-2)**2,(n-2)**2)]
    }


def test_full_check_pool():
    keys={n:answers(n) for n in range(3,9)}
    seen={r["norm_hash"] for topic in TOPICS_SEED for r in skill_bank.variants(topic)}
    for topic in TOPICS_SEED:
        track, num=topic["id"].rsplit("-",1)
        batch=list(check_bank.variants(topic))
        assert len(batch)==18
        for r in batch:
            expected=keys[r["seed_value"]][track][int(num)-1][r["difficulty"]-1]
            assert str(expected)==r["answer"], (topic["id"], r["difficulty"])
            assert r["norm_hash"] not in seen and not detect_legacy_cat_d(r["statement_md"]+r["solution_md"])
            assert evaluate_task_answer(str(expected),Task(**r))["ok"]
            assert not r["commercial_publish_allowed"] and not r["external_ai_allowed"]
            seen.add(r["norm_hash"])
    assert len(seen)==1560


def test_student_policy(monkeypatch):
    from app.routers.exams import _assemble_mock_exam_tasks
    from app.routers.learning import _lecture_statement_norm_hashes, _lecture_structural_family_ids
    from app.generators import generate_task
    monkeypatch.setattr(settings,"PUBLICATION_MODE","development")
    engine=create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            db.add_all(Topic(**t) for t in TOPICS_SEED)
            db.flush()
            skill_bank.seed_skills(db,TOPICS_SEED)
            check_bank.seed_checks(db,TOPICS_SEED)
            legacy=Task(**generate_task("math-1",1,seed=123))
            db.add(legacy)
            db.flush()
            for ch in ("free_practice","assessment","exam"):
                assert not is_task_publishable(db,legacy,channel=ch)[0]
            for t in TOPICS_SEED:
                tid=t["id"]
                items=_ensure_test_tasks(db,tid,exclude_norm_hashes=_lecture_statement_norm_hashes(tid),
                                        exclude_family_ids=_lecture_structural_family_ids(tid))
                assert Counter(x.difficulty for x in items)=={1:4,2:3,3:2}, tid
                assert not any(is_task_publishable(db,x)[0] for x in items)
            for sub,exam,mode in product(("inf","math"),("oge","ege"),("full","quick")):
                chosen,_=_assemble_mock_exam_tasks(db,sub,exam,mode)
                assert len({r.id for r in chosen})==(18 if mode=="full" else 10)
                assert all(r.template_version==check_bank.VERSION for r in chosen)
            row=db.scalar(select(Task).where(Task.template_version==skill_bank.VERSION))
            assert is_task_publishable(db,row)[0]
            row.answer="9999999"
            assert not is_task_publishable(db,row)[0]
            assert not is_task_publishable(db,row,mode="commercial")[0]
    finally:
        engine.dispose()


def test_archive_survives_restart_but_never_returns_to_students(monkeypatch):
    from app.content_governance import apply_task_publishable_sql_filter, register_task_governance
    from app.generators import generate_task
    from app.main import _initialize_bank

    monkeypatch.setattr(settings, "ENABLE_DEMO_LOGIN", False)
    monkeypatch.setattr(settings, "PUBLICATION_MODE", "development")
    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            _initialize_bank(db)
            counts = Counter(db.scalars(select(Task.template_version)))
            assert counts == {skill_bank.VERSION: 624, check_bank.VERSION: 936}
            archived = Task(**generate_task("math-1", 1, seed=123))
            db.add(archived)
            db.flush()
            register_task_governance(db, archived)
            db.commit()
            archived_id = archived.id
            _initialize_bank(db)
            assert Counter(db.scalars(select(Task.template_version))) == counts + Counter([archived.template_version])
            for mode in ("development", "commercial"):
                monkeypatch.setattr(settings, "PUBLICATION_MODE", mode)
                for channel in ("free_practice", "assessment", "exam", "audio", "external_ai"):
                    ok, reason = is_task_publishable(db, db.get(Task, archived_id), channel=channel)
                    assert not ok and "текущий набор" in reason
                    query = select(Task.id).where(Task.id == archived_id)
                    assert db.scalar(apply_task_publishable_sql_filter(query, channel=channel)) is None
    finally:
        engine.dispose()
