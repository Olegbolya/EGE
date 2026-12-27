from __future__ import annotations

import os
import re
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_stage2.db")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-32bytes-minimum-safe")
os.environ.setdefault("ENABLE_DEMO_LOGIN", "true")
os.environ.setdefault("LLM_BASE_URL", "")
os.environ.setdefault("LLM_API_KEY", "")

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.content_governance import (
    compute_structural_family_id,
    is_version_publishable,
)
from app.database import Base, SessionLocal, engine
from app.generators import generate_task
from app.lectures import LECTURES, get_lecture
from app.main import _backfill_legacy_tasks, app
from app.models import (
    AssessmentSession,
    ContentDependency,
    ContentItem,
    ContentPermission,
    ContentReview,
    ContentVersion,
    RightsBasis,
    SpacedReview,
    Task,
    TestSubmission,
    utcnow,
)
from app.topic_seeds import TOPIC_SEED_PREFIXES

TEST_DB_PATH = Path("./test_stage2.db")


@pytest.fixture(scope="module")
def client():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:
        yield c
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login_demo(client: TestClient, role: str) -> str:
    r = client.post("/api/auth/demo-login", json={"role": role})
    assert r.status_code == 200, r.text
    return r.json()["token"]


# ---------------------------------------------------------------------------
# 1. No automatic legal approval anywhere (generator, seed, manual, backfill)
# ---------------------------------------------------------------------------
def test_stage2_no_automatic_legal_approval(client: TestClient):
    adm_t = _login_demo(client, "admin")

    gen_item = generate_task("math-1", 1, seed=424242)
    assert gen_item["origin"] == "internal_template"
    assert gen_item["license"] == "unverified"
    assert gen_item["rights_status"] == "unknown"
    assert gen_item["subject_review_status"] == "draft"
    assert gen_item["editorial_review_status"] == "draft"
    assert gen_item["audio_review_status"] == "draft"
    assert gen_item["commercial_publish_allowed"] is False
    assert gen_item["external_ai_allowed"] is False
    assert gen_item["publish_status"] == "staged"
    assert "external_ai" not in gen_item["allowed_channels"]

    # Seeded tasks in DB must NOT be auto-approved live with INTERNAL-TEMPLATE-2026
    with SessionLocal() as db:
        fake_bases = db.query(RightsBasis).filter(RightsBasis.agreement_ref == "INTERNAL-TEMPLATE-2026").all()
        assert len(fake_bases) == 0
        auto_live = db.query(Task).filter(Task.publish_status == "live", Task.rights_basis_id.is_(None)).all()
        assert len(auto_live) == 0

    # Admin generate endpoint creates unverified staged drafts, never live approved
    gr = client.post("/api/admin/tasks/generate", headers=_auth(adm_t), json={"subject": "math", "count_per_topic": 1})
    assert gr.status_code == 200
    for t in gr.json()["tasks"]:
        assert t["rights_status"] == "unknown"
        assert t["commercial_publish_allowed"] is False
        assert t["external_ai_allowed"] is False
        assert t["publish_status"] != "live"

    # Legacy backfill never auto-approves rows with raw_hash IS NULL
    with SessionLocal() as db:
        legacy = Task(
            topic_id="math-1",
            subject="math",
            exam_type="ege",
            kim_number="6",
            difficulty=1,
            statement_md="Legacy auto-check 2 + 2 = ?",
            answer="4",
            solution_md="4",
            hints=["2+2"],
            source="generated",
            license="own",
            is_active=True,
            raw_hash=None,
        )
        db.add(legacy)
        db.commit()
        leg_id = legacy.id
    _backfill_legacy_tasks()
    with SessionLocal() as db:
        leg = db.get(Task, leg_id)
        assert leg is not None
        assert leg.rights_status == "unknown"
        assert leg.subject_review_status == "draft"
        assert leg.editorial_review_status == "draft"
        assert leg.commercial_publish_allowed is False
        assert leg.external_ai_allowed is False
        assert leg.publish_status == "staged"


# ---------------------------------------------------------------------------
# 2. No commercial publication without confirmed basis & commercial mode gate
# ---------------------------------------------------------------------------
def test_stage2_no_publish_without_confirmed_basis(client: TestClient, monkeypatch):
    adm_t = _login_demo(client, "admin")
    stu_t = _login_demo(client, "student")

    cr = client.post(
        "/api/admin/tasks",
        headers=_auth(adm_t),
        json={
            "topic_id": "math-1",
            "difficulty": 1,
            "origin": "staff",
            "statement_md": "Тестовая задача без договора: сколько будет 3 + 4?",
            "answer": "7",
            "solution_md": "3 + 4 = 7",
        },
    )
    assert cr.status_code == 200
    tid = cr.json()["task"]["id"]

    # Reject placeholder INTERNAL-TEMPLATE-2026 and empty agreement_ref
    for bad_ref in ("", "INTERNAL-TEMPLATE-2026", "TODO"):
        rr = client.post(
            f"/api/admin/tasks/{tid}/rights",
            headers=_auth(adm_t),
            json={
                "rights_status": "approved",
                "basis_type": "staff",
                "holder": "Команда «без Шпор»",
                "agreement_ref": bad_ref,
                "territory": "RU",
                "term_type": "perpetual",
                "allowed_channels": ["free_practice"],
                "commercial": True,
            },
        )
        assert rr.status_code == 400, f"Expected 400 for agreement_ref={bad_ref!r}, got {rr.status_code}"

    # Reject publishing to live without review + valid basis
    pr = client.post(f"/api/admin/tasks/{tid}/publish", headers=_auth(adm_t), json={"channel": "free_practice", "status": "live"})
    assert pr.status_code == 400

    # Commercial mode hides staged/unverified tasks completely
    monkeypatch.setattr(settings, "PUBLICATION_MODE", "commercial")
    meta = client.get("/api/meta/version").json()
    assert meta["publication_mode"] == "commercial"
    assert meta["commercial_ready"] is False
    tasks_r = client.get("/api/tasks?topic_id=math-1", headers=_auth(stu_t))
    assert tasks_r.status_code == 200
    assert tasks_r.json() == []


# ---------------------------------------------------------------------------
# 3. No publication of unregistered declared_dependencies
# ---------------------------------------------------------------------------
def test_stage2_blocks_unregistered_declared_dependencies(client: TestClient):
    adm_t = _login_demo(client, "admin")
    cr = client.post(
        "/api/admin/tasks",
        headers=_auth(adm_t),
        json={
            "topic_id": "math-4",
            "difficulty": 1,
            "origin": "staff",
            "statement_md": "Задача с незарегистрированной схемой: 5 + 5 = ?",
            "answer": "10",
            "solution_md": "5 + 5 = 10",
        },
    )
    tid = cr.json()["task"]["id"]
    assert client.post(
        f"/api/admin/tasks/{tid}/review",
        headers=_auth(adm_t),
        json={"subject_status": "reviewed", "editorial_status": "reviewed", "audio_status": "reviewed"},
    ).status_code == 200
    assert client.post(
        f"/api/admin/tasks/{tid}/rights",
        headers=_auth(adm_t),
        json={
            "rights_status": "approved",
            "basis_type": "staff",
            "holder": "Команда «без Шпор»",
            "agreement_ref": "STAGE2-DEP-TEST-001",
            "territory": "RU",
            "term_type": "perpetual",
            "allowed_channels": ["free_practice"],
            "commercial": True,
            "commercial_publish_allowed": True,
        },
    ).status_code == 200

    with SessionLocal() as db:
        t = db.get(Task, tid)
        cv = db.get(ContentVersion, t.content_version_id)
        cv.declared_dependencies = ["diagram:missing-svg-42"]
        db.commit()
        ok, reason = is_version_publishable(db, cv, channel="free_practice", commercial=True)
        assert ok is False
        assert "diagram:missing-svg-42" in reason

    pub_fail = client.post(
        f"/api/admin/tasks/{tid}/publish",
        headers=_auth(adm_t),
        json={"channel": "free_practice", "status": "live", "commercial": True},
    )
    assert pub_fail.status_code == 400
    assert "незарегистрированные зависимости" in pub_fail.json()["detail"].lower()

    # Register and approve dependency -> now publish succeeds
    with SessionLocal() as db:
        t = db.get(Task, tid)
        dep_item = ContentItem(kind="diagram", topic_id="math-4", origin="staff", ref_key="diagram:missing-svg-42")
        db.add(dep_item)
        db.flush()
        dep_ver = ContentVersion(item_id=dep_item.id, revision=1, payload={"svg": "<svg/>"}, withdrawn=False)
        db.add(dep_ver)
        db.flush()
        dep_basis = RightsBasis(
            type="staff", holder="Команда", agreement_ref="STAGE2-DEP-SVG-001",
            territory="RU", term_type="perpetual", status="approved", reviewed_at=utcnow(),
        )
        db.add(dep_basis)
        db.flush()
        db.add(ContentPermission(basis_id=dep_basis.id, version_id=dep_ver.id, channel="free_practice", commercial=True, allowed=True))
        db.add(ContentReview(version_id=dep_ver.id, subject_status="reviewed", editorial_status="reviewed", audio_status="reviewed", legal_status="approved"))
        db.add(ContentDependency(version_id=t.content_version_id, component_version_id=dep_ver.id, required=True))
        db.commit()

    pub_ok = client.post(
        f"/api/admin/tasks/{tid}/publish",
        headers=_auth(adm_t),
        json={"channel": "free_practice", "status": "live", "commercial": True},
    )
    assert pub_ok.status_code == 200, pub_ok.text


# ---------------------------------------------------------------------------
# 4. Mid-test key revision grades strictly by saved snapshot
# ---------------------------------------------------------------------------
def test_stage2_mid_test_key_change_uses_snapshot(client: TestClient):
    stu_t = _login_demo(client, "student")
    adm_t = _login_demo(client, "admin")

    td = client.get("/api/topics/math-4/test", headers=_auth(stu_t)).json()
    assert td["is_graded"] is True
    assert td["assessment_id"] is not None

    with SessionLocal() as db:
        orig_answers = {it["id"]: db.get(Task, it["id"]).answer for it in td["tasks"]}

    target_tid = td["tasks"][0]["id"]
    rev = client.post(
        f"/api/admin/tasks/{target_tid}/revise-key",
        headers=_auth(adm_t),
        json={"new_answer": "MUTATED_99999", "reason": "Тестовое изменение ключа во время контрольной"},
    )
    assert rev.status_code == 200

    # Student submits the ORIGINAL correct answers -> MUST still pass by snapshot!
    sub = client.post(
        "/api/topics/math-4/test/submit",
        headers=_auth(stu_t),
        json={
            "assessment_id": td["assessment_id"],
            "answers": [{"task_id": it["id"], "answer": orig_answers[it["id"]]} for it in td["tasks"]],
        },
    )
    assert sub.status_code == 200
    res = sub.json()
    assert res["correct_count"] == 9
    assert res["passed"] is True
    assert res["key_changed_during_test"] is True
    assert res["needs_regrade"] is True
    assert res["items"][0]["graded_by_snapshot"] is True
    assert res["items"][0]["key_changed_during_test"] is True


# ---------------------------------------------------------------------------
# 5. Mid-test withdrawal (zero penalty) & mid-lesson TTS withdrawal (403)
# ---------------------------------------------------------------------------
def test_stage2_mid_test_and_mid_lesson_withdrawal(client: TestClient):
    stu_t = _login_demo(client, "student")
    adm_t = _login_demo(client, "admin")

    # Seed an existing SpacedReview stage=3 to verify zero penalty on withdrawal
    with SessionLocal() as db:
        from app.models import User
        stu = db.query(User).filter(User.email == "student@demo.bezshpor.ru").first()
        sr = db.query(SpacedReview).filter(SpacedReview.user_id == stu.id, SpacedReview.topic_id == "math-6").first()
        if sr:
            sr.stage = 3
            sr.interval_days = 14
        else:
            db.add(SpacedReview(user_id=stu.id, topic_id="math-6", stage=3, interval_days=14, last_score_pct=90))
        db.commit()

    td = client.get("/api/topics/math-6/test", headers=_auth(stu_t)).json()
    target_tid = td["tasks"][0]["id"]

    # Withdraw task mid-test
    wd = client.post(
        f"/api/admin/tasks/{target_tid}/withdraw",
        headers=_auth(adm_t),
        json={"reason": "Проверка отзыва во время контрольной", "revoke_rights": False},
    )
    assert wd.status_code == 200

    # Submitting test returns neutral withdrawal notice & replacement_available=True
    sub = client.post(
        "/api/topics/math-6/test/submit",
        headers=_auth(stu_t),
        json={
            "assessment_id": td["assessment_id"],
            "answers": [{"task_id": it["id"], "answer": "1"} for it in td["tasks"]],
        },
    )
    assert sub.status_code == 200
    res = sub.json()
    assert res["invalidated_by_withdrawal"] is True
    assert res["replacement_available"] is True
    assert res["graded"] is False
    assert res["passed"] is False
    assert res["bonus_awarded"] == 0

    with SessionLocal() as db:
        from app.models import User
        stu = db.query(User).filter(User.email == "student@demo.bezshpor.ru").first()
        sr = db.query(SpacedReview).filter(SpacedReview.user_id == stu.id, SpacedReview.topic_id == "math-6").first()
        assert sr.stage == 3  # NO penalty!
        sess = db.get(AssessmentSession, td["assessment_id"])
        assert sess.state == "withdrawn_mid_test"

    # Mid-lesson TTS on withdrawn task MUST return 403
    tts_r = client.post(
        "/api/tts",
        headers=_auth(stu_t),
        json={"text": "Озвучить отозванную задачу", "mascot": "pifagor", "task_id": target_tid},
    )
    assert tts_r.status_code == 403


# ---------------------------------------------------------------------------
# 6. Mandatory assessment_id for зачёт & structural family exclusion
# ---------------------------------------------------------------------------
def test_stage2_mandatory_assessment_id_and_family_exclusion(client: TestClient):
    stu_t = _login_demo(client, "student")

    td = client.get("/api/topics/math-7/test", headers=_auth(stu_t)).json()
    assert td["is_graded"] is True
    assert len(td["tasks"]) == 9
    with SessionLocal() as db:
        all_right = [{"task_id": it["id"], "answer": db.get(Task, it["id"]).answer} for it in td["tasks"]]

    # Even 9/9 right WITHOUT assessment_id MUST NOT count as graded зачёт!
    sub = client.post(
        "/api/topics/math-7/test/submit",
        headers=_auth(stu_t),
        json={"answers": all_right},
    )
    assert sub.status_code == 200
    res = sub.json()
    assert res["graded"] is False
    assert res["passed"] is False
    assert res["bonus_awarded"] == 0
    assert res["ungraded_reason"] == "missing_assessment_id"

    # Verify structural family exclusion against lecture examples & checks
    lec = get_lecture("math-7")
    lec_fams = set()
    for seg in lec["segments"]:
        if seg.get("problem_statement"):
            lec_fams.add(compute_structural_family_id("math-7", seg["problem_statement"]))
        if (seg.get("check") or {}).get("q"):
            lec_fams.add(compute_structural_family_id("math-7", seg["check"]["q"]))
    for t in td["tasks"]:
        assert compute_structural_family_id("math-7", t["statement_md"]) not in lec_fams


# ---------------------------------------------------------------------------
# 7. All 4 curated pilot walkthroughs embedded (zero dead pilot_sample)
# ---------------------------------------------------------------------------
def test_stage2_four_pilots_visible_in_segments(client: TestClient):
    stu_t = _login_demo(client, "student")
    expected_pilots = {
        "math-5": ("math-5-ex2", "0.1", "0.3"),
        "inf-1": ("inf-1-ex2", "7", "11"),
        "oge-math-2": ("oge-math-2-s7", "6; 5", "7; 4"),
        "oge-inf-1": ("oge-inf-1-ex1", "20", "4"),
    }
    for tid, (pid, main_ans, tr_ans) in expected_pilots.items():
        r = client.get(f"/api/topics/{tid}", headers=_auth(stu_t))
        assert r.status_code == 200
        lec = r.json()["lecture"]
        assert "pilot_sample" not in lec, f"{tid} still has dead pilot_sample"
        matches = [s for s in lec["segments"] if s["id"] == pid]
        assert len(matches) == 1, f"{tid} missing pilot segment {pid}"
        seg = matches[0]
        assert seg.get("editorial_pilot") is True
        chk = seg["check"]
        assert str(chk["answer"]) == main_ans
        assert isinstance(chk.get("wrong_answer_feedback"), dict) and len(chk["wrong_answer_feedback"]) >= 2
        assert isinstance(chk.get("transfer"), dict)
        assert str(chk["transfer"]["answer"]) == tr_ans
        assert seg.get("speech") and len(seg["speech"]) >= 120


# ---------------------------------------------------------------------------
# 8. Zero universal boilerplate, full question in speech, specific non-spoiling hints
# ---------------------------------------------------------------------------
def test_stage2_zero_boilerplate_and_specific_hints():
    banned = (
        "проверь знак",
        "сверь с формулой",
        "сверь промежуточный шаг",
        "подставь числа",
        "шаг 1 (на что обратить внимание)",
        "шаг 1: перечитай условие",
        "проверь, не потерян ли знак",
        "чаще всего ошибаются в знаке, порядке действий",
        "по аналогии с примером:",
        "итоговое значение по шагам:",
        "пошаговый итог по блоку",
        "повторная подсказка: перепроверь",
        "полный разбор: подставь",
    )
    total = 0
    for tid, lec in sorted(LECTURES.items()):
        assert "pilot_sample" not in lec
        for seg in lec["segments"]:
            total += 1
            sid = seg["id"]
            for fld in ("plain_explanation", "why_formula", "concrete_example", "typical_mistake", "mistake_reason"):
                val = str(seg.get(fld) or "")
                assert val.strip(), f"{sid}.{fld} empty"
                for bp in banned:
                    assert bp not in val.lower(), f"{sid}.{fld} has banned '{bp}'"
            assert isinstance(seg.get("intermediate_steps"), list) and len(seg["intermediate_steps"]) >= 3
            chk = seg.get("check") or {}
            sh = str(chk.get("step_hint") or "")
            mg = str(chk.get("mistake_guide") or "")
            ex = str(chk.get("explanation") or "")
            assert len({sh, mg, ex}) == 3, f"{sid} check tiers not distinct"
            for txt in (sh, mg, ex):
                for bp in banned:
                    assert bp not in txt.lower(), f"{sid} check has banned '{bp}'"
            ans = str(chk.get("answer") or "").strip().lower()
            if ans:
                assert not re.search(r"ответ\s*[:—-]?\s*" + re.escape(ans) + r"(?:\b|$)", sh.lower()), f"{sid} step_hint spoils answer"
            # Full question preserved in worked_example speech
            if seg.get("segment_role") == "worked_example" and "Условие:" in (seg.get("speech") or ""):
                after = seg["speech"].split("Условие:", 1)[1][:240]
                assert "…" not in after, f"{sid} truncates speech"
    assert total == 484


# ---------------------------------------------------------------------------
# 9. All 156 (topic, difficulty) pairs >= 20/100 unique & >= 2 structural families
# ---------------------------------------------------------------------------
def test_stage2_all_156_pairs_diverse_and_multifamily():
    topics = sorted(TOPIC_SEED_PREFIXES.keys())
    assert len(topics) == 52
    for tid in topics:
        for d in (1, 2, 3):
            stmts = set()
            fams = set()
            for s in range(310000, 310100):
                it = generate_task(tid, d, seed=s)
                stmts.add(it["statement_md"])
                fams.add(compute_structural_family_id(tid, it["statement_md"]))
            assert len(stmts) >= 20, f"{tid}:d{d} only {len(stmts)}/100 unique"
            assert len(fams) >= 2, f"{tid}:d{d} only {len(fams)} structural family"
