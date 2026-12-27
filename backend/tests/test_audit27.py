from __future__ import annotations

import os
import re
from datetime import timedelta
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_audit27.db")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-32bytes-minimum-safe")
os.environ.setdefault("ENABLE_DEMO_LOGIN", "true")
os.environ.setdefault("LLM_BASE_URL", "")
os.environ.setdefault("LLM_API_KEY", "")

import pytest
from fastapi.testclient import TestClient

from app.content_governance import (
    compute_norm_hash,
    is_family_withdrawn,
    is_version_publishable,
    register_task_governance,
    withdraw_version_cascade,
)
from app.database import Base, SessionLocal, engine
from app.generators import generate_batch_for_topic, generate_task
from app.helpers import evaluate_typed_answer
from app.lectures import LECTURES, get_lecture
from app.main import app
from app.models import (
    ContentDependency,
    ContentItem,
    ContentPermission,
    ContentRelease,
    ContentReview,
    ContentVersion,
    RightsBasis,
    Task,
    TestSubmission,
    User,
    utcnow,
)
from app.seed import seed_database
from app.topic_seeds import TOPIC_SEED_PREFIXES

TEST_DB_PATH = Path("./test_audit27.db")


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


def _norm_key(text: str) -> str:
    s = re.sub(r"```(?:python)?\s*", " ", str(text or ""), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s.replace("```", " ").replace("`", "").replace("**", "")).strip()


# ---------------------------------------------------------------------------
# R01: ai_draft with is_active=true MUST stay a blocked draft
# ---------------------------------------------------------------------------
def test_r01_ai_draft_cannot_auto_activate(client: TestClient):
    adm_t = _login_demo(client, "admin")
    stu_t = _login_demo(client, "student")
    r = client.post(
        "/api/admin/tasks",
        headers=_auth(adm_t),
        json={
            "topic_id": "math-1",
            "difficulty": 1,
            "source": "ai_draft",
            "statement_md": "Уникальный черновик R01 x+1=5",
            "answer": "4",
            "solution_md": "x = 4",
            "is_active": True,
        },
    )
    assert r.status_code == 200, r.text
    task = r.json()["task"]
    assert task["is_active"] is False
    assert task["publish_status"] == "blocked"
    assert task["review_status"] == "draft"
    assert task["rights_status"] == "unknown"
    assert task["origin"] == "ai_assisted"

    # Cannot directly activate via PATCH
    patch_r = client.patch(
        f"/api/admin/tasks/{task['id']}",
        headers=_auth(adm_t),
        json={"is_active": True},
    )
    assert patch_r.status_code == 400

    # Student cannot access via list or direct attempt
    lst = client.get("/api/tasks?topic_id=math-1&limit=100")
    assert lst.status_code == 200
    assert int(lst.headers.get("X-Total-Count", "0")) >= 12
    assert all(x["id"] != task["id"] for x in lst.json())

    att = client.post(
        f"/api/tasks/{task['id']}/attempt",
        headers=_auth(stu_t),
        json={"answer": "4"},
    )
    assert att.status_code == 404


# ---------------------------------------------------------------------------
# R02: Paid-only task without external_ai sends ZERO external LLM calls
# ---------------------------------------------------------------------------
def test_r02_paid_only_blocks_external_ai_context(client: TestClient, monkeypatch):
    import app.llm_gateway as lg

    calls: list[str] = []

    def _fake_llm(base_url, api_key, model, sys_prompt, user_prompt):
        calls.append(user_prompt)
        return "should not happen"

    monkeypatch.setattr(lg, "_call_openai_compat", _fake_llm)

    adm_t = _login_demo(client, "admin")
    stu_t = _login_demo(client, "student")
    secret_stmt = "СЕКРЕТНОЕ_УСЛОВИЕ_R02 найди 2+2"
    r = client.post(
        "/api/admin/tasks",
        headers=_auth(adm_t),
        json={
            "topic_id": "math-1",
            "difficulty": 1,
            "origin": "staff",
            "statement_md": secret_stmt,
            "answer": "4",
            "solution_md": "2+2=4",
        },
    )
    tid = r.json()["task"]["id"]
    assert client.post(f"/api/admin/tasks/{tid}/review", headers=_auth(adm_t), json={"subject_status": "reviewed"}).status_code == 200
    assert client.post(
        f"/api/admin/tasks/{tid}/rights",
        headers=_auth(adm_t),
        json={
            "rights_status": "approved",
            "basis_type": "staff",
            "holder": "без Шпор",
            "agreement_ref": "STAFF-CONTRACT-TEST-001",
            "territory": "RU",
            "term_type": "perpetual",
            "allowed_channels": ["paid_practice"],  # NO external_ai!
            "commercial": True,
        },
    ).status_code == 200
    assert client.post(
        f"/api/admin/tasks/{tid}/publish",
        headers=_auth(adm_t),
        json={"channel": "paid_practice", "status": "live"},
    ).status_code == 200

    chat_r = client.post(
        "/api/tutor/chat",
        headers=_auth(stu_t),
        json={"subject": "math", "message": "Подскажи первый шаг", "task_id": tid},
    )
    assert chat_r.status_code == 200
    body = chat_r.json()
    assert body["ai_context_restricted"] is True
    assert "разбор редактора" in body["reply"].lower()
    assert len(calls) == 0


# ---------------------------------------------------------------------------
# R03: Withdrawn dependency blocks lecture segment AND TTS audio
# ---------------------------------------------------------------------------
def test_r03_withdrawn_dependency_blocks_lecture_and_audio(client: TestClient, monkeypatch):
    import app.routers.tutor as tutor_mod

    tts_calls = {"n": 0}

    def _fake_tts(text, mascot):
        tts_calls["n"] += 1
        return b"ID3", "audio/mpeg", False, "denis", {"d": 1000, "c": []}

    monkeypatch.setattr(tutor_mod, "synthesize_speech_with_timings", _fake_tts)

    with SessionLocal() as db:
        diag_item = ContentItem(kind="diagram", topic_id="math-1", origin="staff", ref_key="diagram:r03-test")
        seg_item = ContentItem(kind="lecture_seg", topic_id="math-1", origin="staff", ref_key="lecture_seg:math-1-s2")
        db.add_all([diag_item, seg_item])
        db.flush()
        diag_ver = ContentVersion(item_id=diag_item.id, revision=1, payload={}, raw_hash="r1", norm_hash="n1")
        seg_ver = ContentVersion(item_id=seg_item.id, revision=1, payload={}, raw_hash="r2", norm_hash="n2")
        db.add_all([diag_ver, seg_ver])
        db.flush()
        db.add(ContentDependency(version_id=seg_ver.id, component_version_id=diag_ver.id, relation="embeds", required=True))
        basis = RightsBasis(type="staff", holder="Test", agreement_ref="STAFF-CONTRACT-R03", territory="RU", term_type="perpetual", status="approved")
        db.add(basis)
        db.flush()
        for ver in (diag_ver, seg_ver):
            db.add(ContentReview(version_id=ver.id, subject_status="reviewed", editorial_status="reviewed", audio_status="reviewed"))
            for ch in ("free_practice", "audio"):
                db.add(ContentPermission(basis_id=basis.id, version_id=ver.id, channel=ch, commercial=True, allowed=True))
        db.commit()

        assert is_version_publishable(db, seg_ver, channel="free_practice")[0] is True
        withdraw_version_cascade(db, diag_ver.id, reason="Спорная схема R03")
        db.commit()
        assert is_version_publishable(db, seg_ver, channel="free_practice")[0] is False
        assert is_version_publishable(db, seg_ver, channel="audio")[0] is False

    lec_r = client.get("/api/topics/math-1")
    assert lec_r.status_code == 200
    seg2 = [s for s in lec_r.json()["lecture"]["segments"] if s["id"] == "math-1-s2"][0]
    assert seg2.get("withdrawn") is True

    stu_t = _login_demo(client, "student")
    tts_r = client.post(
        "/api/tts",
        headers=_auth(stu_t),
        json={"text": "Тестовый текст", "mascot": "pifagor", "lecture_segment_id": "math-1-s2"},
    )
    assert tts_r.status_code == 403
    assert tts_calls["n"] == 0


# ---------------------------------------------------------------------------
# R04: Expired license blocks delayed TTS synthesis
# ---------------------------------------------------------------------------
def test_r04_expired_license_blocks_delayed_tts(client: TestClient, monkeypatch):
    import app.routers.tutor as tutor_mod

    tts_calls = {"n": 0}

    def _fake_tts(text, mascot):
        tts_calls["n"] += 1
        return b"ID3", "audio/mpeg", False, "denis", {"d": 1000, "c": []}

    monkeypatch.setattr(tutor_mod, "synthesize_speech_with_timings", _fake_tts)

    with SessionLocal() as db:
        item = ContentItem(kind="task", topic_id="math-1", origin="licensed", ref_key="task:r04-exp")
        db.add(item)
        db.flush()
        ver = ContentVersion(item_id=item.id, revision=1, payload={}, raw_hash="e1", norm_hash="e2")
        db.add(ver)
        db.flush()
        expired_basis = RightsBasis(
            type="licensed",
            holder="Publisher",
            territory="RU",
            term_type="fixed",
            valid_until=utcnow() - timedelta(minutes=5),
            status="approved",
        )
        db.add(expired_basis)
        db.flush()
        db.add(ContentReview(version_id=ver.id, subject_status="reviewed"))
        db.add(ContentPermission(basis_id=expired_basis.id, version_id=ver.id, channel="audio", commercial=True, allowed=True))
        db.commit()
        ver_id = ver.id

    stu_t = _login_demo(client, "student")
    tts_r = client.post(
        "/api/tts",
        headers=_auth(stu_t),
        json={"text": "Озвучить просроченное", "mascot": "pifagor", "content_version_id": ver_id},
    )
    assert tts_r.status_code == 403
    assert tts_calls["n"] == 0


# ---------------------------------------------------------------------------
# R05: Withdrawn seeded record is NOT re-cloned on repeated seed_database()
# ---------------------------------------------------------------------------
def test_r05_withdrawn_seeded_record_not_recloned_on_reseed(client: TestClient):
    adm_t = _login_demo(client, "admin")
    with SessionLocal() as db:
        t = db.query(Task).filter(Task.topic_id == "inf-14").first()
        assert t is not None
        tid = t.id
        before_count = db.query(Task).filter(Task.topic_id == "inf-14").count()

    w_r = client.post(
        f"/api/admin/tasks/{tid}/withdraw",
        headers=_auth(adm_t),
        json={"reason": "Тест R05", "revoke_rights": False},
    )
    assert w_r.status_code == 200

    with SessionLocal() as db:
        assert is_family_withdrawn(db, "inf-14") is True
        seed_database(db)
        db.commit()
        after_count = db.query(Task).filter(Task.topic_id == "inf-14").count()
        assert after_count == before_count
        still_t = db.get(Task, tid)
        assert still_t.publish_status == "withdrawn"
        assert still_t.is_active is False


# ---------------------------------------------------------------------------
# G01–G04: Typed answer evaluator
# ---------------------------------------------------------------------------
def test_g01_to_g04_typed_answer_evaluator():
    # G01: Ordered tuple (-5, 6) passes, (6, -5) fails
    assert evaluate_typed_answer("(-5, 6)", "-5; 6", answer_type="ordered_tuple")["ok"] is True
    assert evaluate_typed_answer("-5; 6", "-5; 6", answer_type="ordered_tuple")["ok"] is True
    assert evaluate_typed_answer("(6, -5)", "-5; 6", answer_type="ordered_tuple")["ok"] is False
    assert evaluate_typed_answer("6; -5", "-5; 6", answer_type="ordered_tuple")["ok"] is False

    # G02: Leading-zero digit string
    assert evaluate_typed_answer("001", "001", answer_type="digit_string")["ok"] is True
    assert evaluate_typed_answer("1", "001", answer_type="digit_string")["ok"] is False
    assert evaluate_typed_answer("01", "001", answer_type="digit_string")["ok"] is False

    # G03: Exact decimals & fractions
    assert evaluate_typed_answer("0,50", "0.5", answer_type="decimal")["ok"] is True
    assert evaluate_typed_answer("2/6", "1/3", answer_type="exact_fraction")["ok"] is True
    assert evaluate_typed_answer("0.33", "1/3", answer_type="exact_fraction")["ok"] is False
    assert evaluate_typed_answer("0,33", "1/3", answer_type="exact_fraction")["ok"] is False

    # G04: Unordered set rejects missing, extra, duplicate
    assert evaluate_typed_answer("2; 5", "2; 5", answer_type="set")["ok"] is True
    assert evaluate_typed_answer("5; 2", "2; 5", answer_type="set")["ok"] is True
    assert evaluate_typed_answer("2; 2", "2; 5", answer_type="set")["ok"] is False
    assert evaluate_typed_answer("2", "2; 5", answer_type="set")["ok"] is False
    assert evaluate_typed_answer("2; 5; 7", "2; 5", answer_type="set")["ok"] is False


# ---------------------------------------------------------------------------
# G05: Incomplete set returns ungraded mode without dividing by 9
# ---------------------------------------------------------------------------
def test_g05_incomplete_test_ungraded_no_div_by_9(client: TestClient):
    stu_t = _login_demo(client, "student")
    # inf-14 was withdrawn in R05 so pool generation is disabled; mark remaining inactive except 5 tasks
    from app.content_governance import compute_structural_family_id

    lec_14 = get_lecture("inf-14")
    lec_fams_14 = set()
    for seg in lec_14["segments"]:
        if seg.get("problem_statement"):
            lec_fams_14.add(compute_structural_family_id("inf-14", seg["problem_statement"]))
        if (seg.get("check") or {}).get("q"):
            lec_fams_14.add(compute_structural_family_id("inf-14", seg["check"]["q"]))

    with SessionLocal() as db:
        rows = db.query(Task).filter(Task.topic_id == "inf-14").order_by(Task.difficulty.asc(), Task.id.asc()).all()
        practice_kept = 0
        disjoint_kept = 0
        for row in rows:
            if row.publish_status == "withdrawn":
                continue
            fid = compute_structural_family_id("inf-14", row.statement_md)
            if practice_kept < 3 and fid in lec_fams_14:
                row.is_active = True
                row.publish_status = "staged"
                practice_kept += 1
            elif disjoint_kept < 2 and fid not in lec_fams_14:
                row.is_active = True
                row.publish_status = "staged"
                disjoint_kept += 1
            else:
                row.is_active = False
                row.publish_status = "blocked"
        # Guarantee at least 1 disjoint task if first 3 weren't in lec_fams_14
        if disjoint_kept == 0:
            for row in rows:
                if row.publish_status == "withdrawn":
                    continue
                if compute_structural_family_id("inf-14", row.statement_md) not in lec_fams_14:
                    row.is_active = True
                    row.publish_status = "staged"
                    break
        db.commit()

    get_r = client.get("/api/topics/inf-14/test", headers=_auth(stu_t))
    assert get_r.status_code == 200
    td = get_r.json()
    assert 1 <= td["total"] <= 5
    assert td["is_graded"] is False
    assert td["incomplete_notice"] is not None

    with SessionLocal() as db:
        ans_payload = []
        for t_pub in td["tasks"]:
            t_db = db.get(Task, t_pub["id"])
            ans_payload.append({"task_id": t_pub["id"], "answer": t_db.answer})

    sub_r = client.post(
        "/api/topics/inf-14/test/submit",
        headers=_auth(stu_t),
        json={"assessment_id": td["assessment_id"], "answers": ans_payload},
    )
    assert sub_r.status_code == 200
    res = sub_r.json()
    assert res["graded"] is False
    assert res["passed"] is False
    assert res["total"] == len(ans_payload)
    assert res["score_pct"] == 100  # NOT 5/9 = 56%!


# ---------------------------------------------------------------------------
# G06, G07, G08, G09: Integrity, Idempotency, Exact Threshold, Key Revision
# ---------------------------------------------------------------------------
def test_g06_g07_g08_g09_assessment_integrity(client: TestClient):
    stu_t = _login_demo(client, "student")
    adm_t = _login_demo(client, "admin")

    # G08: 6/9 MUST fail, 7/9 MUST pass
    t6 = client.get("/api/topics/math-2/test", headers=_auth(stu_t)).json()
    assert t6["total"] == 9
    assert t6["is_graded"] is True
    with SessionLocal() as db:
        ans6 = [
            {"task_id": item["id"], "answer": db.get(Task, item["id"]).answer if i < 6 else "WRONG_XYZ"}
            for i, item in enumerate(t6["tasks"])
        ]
        # G06: inject duplicate & foreign task ID
        foreign = db.query(Task).filter(Task.topic_id == "math-3").first()
        ans6.append({"task_id": t6["tasks"][0]["id"], "answer": "WRONG"})
        ans6.append({"task_id": foreign.id, "answer": foreign.answer})

    r6 = client.post(
        "/api/topics/math-2/test/submit",
        headers=_auth(stu_t),
        json={"assessment_id": t6["assessment_id"], "answers": ans6},
    )
    assert r6.status_code == 200
    d6 = r6.json()
    assert d6["correct_count"] == 6
    assert d6["total"] == 9
    assert d6["passed"] is False

    # G07: Double submit returns idempotent replay with 0 bonus
    r6_dup = client.post(
        "/api/topics/math-2/test/submit",
        headers=_auth(stu_t),
        json={"assessment_id": t6["assessment_id"], "answers": ans6},
    )
    assert r6_dup.status_code == 200
    assert r6_dup.json()["idempotent_replay"] is True
    assert r6_dup.json()["bonus_awarded"] == 0

    # 7/9 passes
    t7 = client.get("/api/topics/math-3/test", headers=_auth(stu_t)).json()
    with SessionLocal() as db:
        ans7 = [
            {"task_id": item["id"], "answer": db.get(Task, item["id"]).answer if i < 7 else "WRONG_XYZ"}
            for i, item in enumerate(t7["tasks"])
        ]
    r7 = client.post(
        "/api/topics/math-3/test/submit",
        headers=_auth(stu_t),
        json={"assessment_id": t7["assessment_id"], "answers": ans7},
    )
    assert r7.status_code == 200
    assert r7.json()["correct_count"] == 7
    assert r7.json()["passed"] is True

    # G09: Revising key flags historical TestSubmission without altering score
    target_tid = t7["tasks"][0]["id"]
    rev_r = client.post(
        f"/api/admin/tasks/{target_tid}/revise-key",
        headers=_auth(adm_t),
        json={"new_answer": "99999", "reason": "Проверка процедуры G09"},
    )
    assert rev_r.status_code == 200
    assert rev_r.json()["flagged_submissions"] >= 1
    with SessionLocal() as db:
        sub = db.query(TestSubmission).filter(TestSubmission.assessment_id == t7["assessment_id"]).first()
        assert sub is not None
        assert sub.needs_regrade is True
        assert sub.correct_count == 7  # historical score NOT silently rewritten


# ---------------------------------------------------------------------------
# L01, L02, L03: Lectures zero truncation, 3-tier pedagogy, zero bank collisions
# ---------------------------------------------------------------------------
def test_l01_l02_l03_lectures_quality():
    total = 0
    for tid, lec in sorted(LECTURES.items()):
        prefixes = [TOPIC_SEED_PREFIXES[tid]]
        if tid == "inf-1":
            prefixes.append(103)
        if tid == "inf-2":
            prefixes.append(104)
        bank = set()
        for p in prefixes:
            for item in generate_batch_for_topic(tid, counts={1: 5, 2: 4, 3: 3}, seed_prefix=p):
                bank.add(_norm_key(item["statement_md"]))
        for seg in lec["segments"]:
            total += 1
            sp = seg.get("speech") or ""
            # L01: no mid-condition ellipsis truncation
            if "Условие:" in sp:
                assert "…" not in sp.split("Условие:", 1)[1][:220], f"Truncated speech in {seg['id']}"
            # L02: distinct 3-tier check hints/explanations
            chk = seg.get("check") or {}
            assert len({chk.get("step_hint"), chk.get("mistake_guide"), chk.get("explanation")}) == 3, seg["id"]
            # L03: zero collisions with seeded bank
            if seg.get("problem_statement"):
                assert _norm_key(seg["problem_statement"]) not in bank, seg["id"]
            if chk.get("q"):
                assert _norm_key(chk["q"]) not in bank, seg["id"]
    assert total == 484

    # Verify math-5-s7 no longer leaks "1/3" or "0,33" in prompt and uses exact_fraction
    s7 = [s for s in get_lecture("math-5")["segments"] if s["id"] == "math-5-s7"][0]
    assert "1/3" not in s7["check"]["q"]
    assert "0,33" not in s7["check"]["q"]
    assert s7["check"]["answer_type"] == "exact_fraction"

    # Verify oge-inf-12 explicit module separation
    oi12 = get_lecture("oge-inf-12")["segments"]
    assert any("Робот" in (s.get("module_part") or "") for s in oi12)
    assert any("Агрегаты" in (s.get("module_part") or "") for s in oi12)


# ---------------------------------------------------------------------------
# U01: OGE re-diagnostic with target_score=4 persists 4
# ---------------------------------------------------------------------------
def test_u01_oge_rediagnostic_target_score_persists_4(client: TestClient):
    stu_t = _login_demo(client, "student")
    start_r = client.get("/api/diagnostic/start?exam_type=oge", headers=_auth(stu_t))
    assert start_r.status_code == 200
    tasks = start_r.json()["tasks"]
    sub_r = client.post(
        "/api/diagnostic/submit",
        headers=_auth(stu_t),
        json={
            "exam_type": "oge",
            "target_score": 4,
            "hours_per_week": 5,
            "answers": [{"task_id": t["id"], "answer": "1"} for t in tasks],
        },
    )
    assert sub_r.status_code == 200
    assert sub_r.json()["diag"]["target_score"] == 4
    me = client.get("/api/auth/me", headers=_auth(stu_t)).json()
    assert me["user"]["target_score"] == 4


# ---------------------------------------------------------------------------
# U02: Billing idempotency, revoke payment method & refund request
# ---------------------------------------------------------------------------
def test_u02_billing_idempotency_revoke_and_refund(client: TestClient):
    stu_t = _login_demo(client, "student")
    o1 = client.post(
        "/api/orders",
        headers=_auth(stu_t),
        json={"tariff_code": "math_1m", "payment_method": "sbp", "idempotency_key": "idem-u02-key"},
    )
    o2 = client.post(
        "/api/orders",
        headers=_auth(stu_t),
        json={"tariff_code": "math_1m", "payment_method": "sbp", "idempotency_key": "idem-u02-key"},
    )
    assert o1.status_code == 200 and o2.status_code == 200
    oid = o1.json()["order"]["id"]
    assert o2.json()["order"]["id"] == oid
    assert o2.json().get("idempotent_replay") is True

    c1 = client.post(f"/api/orders/{oid}/confirm-demo", headers=_auth(stu_t))
    c2 = client.post(f"/api/orders/{oid}/confirm-demo", headers=_auth(stu_t))
    assert c1.status_code == 200 and c2.status_code == 200
    assert c1.json()["receipt_demo"]["is_fiscal_receipt"] is False
    assert c2.json().get("idempotent_replay") is True

    rev = client.post(f"/api/orders/{oid}/revoke-payment-method", headers=_auth(stu_t))
    assert rev.status_code == 200
    assert rev.json()["order"]["payment_method_revoked"] is True
    assert rev.json()["order"]["auto_renew"] is False

    ref = client.post(
        f"/api/orders/{oid}/refund-request",
        headers=_auth(stu_t),
        json={"reason": "Тестовый запрос возврата"},
    )
    assert ref.status_code == 200
    assert ref.json()["refund_status"] == "requested"
    assert ref.json()["ticket_number"].startswith("BS-")


# ---------------------------------------------------------------------------
# Skill matrix v2 coverage in mock exams + content issues + diversity
# ---------------------------------------------------------------------------
def test_mock_exam_skill_matrix_and_diversity(client: TestClient):
    stu_t = _login_demo(client, "student")
    q_ex = client.post("/api/exams/start", headers=_auth(stu_t), json={"subject": "math", "exam_type": "ege", "mode": "quick"}).json()
    assert q_ex["skill_matrix_version"] == "2026-v2"
    assert q_ex["covered_topics_count"] >= 8

    f_ex = client.post("/api/exams/start", headers=_auth(stu_t), json={"subject": "math", "exam_type": "ege", "mode": "full"}).json()
    assert f_ex["covered_topics_count"] >= 12

    # Content issue report without chat history
    iss = client.post(
        "/api/content/issues",
        headers=_auth(stu_t),
        json={"task_id": q_ex["tasks"][0]["id"], "reason": "typo", "comment": "Тест"},
    )
    assert iss.status_code == 200
    assert iss.json()["ticket_number"].startswith("BS-")

    # Expanded generators diversity sanity check
    for tid, d in (("inf-10", 1), ("inf-10", 2), ("oge-inf-8", 2), ("oge-inf-8", 3), ("math-12", 3), ("math-14", 3)):
        seen = {generate_task(tid, d, seed=s)["statement_md"] for s in range(310000, 310100)}
        assert len(seen) >= 40, f"{tid} d{d} only {len(seen)}"
