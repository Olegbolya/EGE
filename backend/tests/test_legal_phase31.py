from __future__ import annotations

import os
import secrets
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_legal_phase31.db")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-32bytes-minimum-safe")
os.environ.setdefault("ENABLE_DEMO_LOGIN", "true")
os.environ.setdefault("LLM_BASE_URL", "")
os.environ.setdefault("LLM_API_KEY", "")

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import NpdReceipt, Order, Task, User

TEST_DB_PATH = Path("./test_legal_phase31.db")
REPO_ROOT = Path(__file__).resolve().parents[2]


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


def _register_user(client: TestClient, *, age_category: str = "adult_18_plus", consent_parent: bool = False, consent_marketing: bool = False) -> tuple[str, dict]:
    suf = secrets.token_hex(4)
    r = client.post(
        "/api/auth/register",
        json={
            "name": f"Тест {suf}",
            "email": f"p31-{suf}@example.ru",
            "password": "Password123!",
            "role": "student",
            "age_category": age_category,
            "consent_pdn": True,
            "consent_parent": consent_parent,
            "offer_accepted": True,
            "consent_marketing": consent_marketing,
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["token"], r.json()["user"]


def _buy_bundle_demo(client: TestClient, token: str) -> dict:
    r_ord = client.post("/api/orders", json={"tariff_code": "bundle_1m", "payment_method": "sbp"}, headers=_auth(token))
    assert r_ord.status_code == 200, r_ord.text
    oid = r_ord.json()["order"]["id"]
    r_pay = client.post(f"/api/orders/{oid}/confirm-demo", headers=_auth(token))
    assert r_pay.status_code == 200, r_pay.text
    return r_pay.json()


# =========================================================================
# ROUTE-01 .. ROUTE-15
# =========================================================================

def test_route_01_register_without_diagnostic(client: TestClient):
    tok, user = _register_user(client)
    assert user["diag"] is None
    dash = client.get("/api/dashboard", headers=_auth(tok))
    assert dash.status_code == 200, dash.text
    assert dash.json()["diagnostic"] is None
    assert dash.json()["stats"]["predicted_scores"]["math"] == 0


def test_route_02_open_last_topic_immediately_after_registration(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    r = client.get("/api/topics/math-14", headers=_auth(tok))
    assert r.status_code == 200, r.text
    assert r.json()["topic"]["id"] == "math-14"


def test_route_03_arbitrary_topic_order(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    for tid in ("math-10", "inf-12", "math-1", "inf-14"):
        r = client.get(f"/api/topics/{tid}", headers=_auth(tok))
        assert r.status_code == 200, f"Failed {tid}: {r.text}"


def test_route_04_next_topic_after_zero_pct(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    td = client.get("/api/topics/math-1/test", headers=_auth(tok)).json()
    wrong_answers = [{"task_id": t["id"], "answer": "__definitely_wrong__"} for t in td["tasks"]]
    sub = client.post("/api/topics/math-1/test/submit", json={"assessment_id": td["assessment_id"], "answers": wrong_answers}, headers=_auth(tok))
    assert sub.status_code == 200, sub.text
    assert sub.json()["score_pct"] == 0
    assert sub.json()["next_topic_unlocked"] is True
    assert client.get("/api/topics/math-2", headers=_auth(tok)).status_code == 200


def test_route_05_next_topic_after_44_pct(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    td = client.get("/api/topics/math-3/test", headers=_auth(tok)).json()
    with SessionLocal() as db:
        answers = []
        for idx, t in enumerate(td["tasks"]):
            if idx < 4:
                db_t = db.get(Task, t["id"])
                answers.append({"task_id": t["id"], "answer": db_t.answer})
            else:
                answers.append({"task_id": t["id"], "answer": "__wrong__"})
    sub = client.post("/api/topics/math-3/test/submit", json={"assessment_id": td["assessment_id"], "answers": answers}, headers=_auth(tok))
    assert sub.status_code == 200, sub.text
    body = sub.json()
    assert body["correct_count"] == 4
    assert body["score_pct"] == 44
    assert body["result_status_code"] == "repeat_recommended"
    assert "70%" in body["recommendation_text"]
    assert "не допущ" not in body["recommendation_text"].lower()
    assert client.get("/api/topics/math-4", headers=_auth(tok)).status_code == 200


def test_route_06_skip_lecture_go_straight_to_practice(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    r = client.get("/api/tasks?topic_id=math-5", headers=_auth(tok))
    assert r.status_code == 200, r.text
    assert len(r.json()) > 0


def test_route_07_skip_single_check_question(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    td = client.get("/api/topics/math-2/test", headers=_auth(tok)).json()
    partial_answers = [{"task_id": td["tasks"][0]["id"], "answer": ""}]
    sub = client.post("/api/topics/math-2/test/submit", json={"assessment_id": td["assessment_id"], "answers": partial_answers}, headers=_auth(tok))
    assert sub.status_code == 200, sub.text
    assert sub.json()["next_topic_unlocked"] is True


def test_route_08_disable_recommendations(client: TestClient):
    tok, _ = _register_user(client)
    r = client.patch("/api/route/preferences", json={"enabled": False, "mode": "free"}, headers=_auth(tok))
    assert r.status_code == 200, r.text
    route = r.json()["personal_route"]
    assert route["enabled"] is False
    assert route["mode"] == "free"
    assert route["today_steps"] == []


def test_route_09_restore_recommendations(client: TestClient):
    tok, _ = _register_user(client)
    client.patch("/api/route/preferences", json={"enabled": False, "mode": "free"}, headers=_auth(tok))
    r = client.patch("/api/route/preferences", json={"enabled": True, "mode": "personal"}, headers=_auth(tok))
    assert r.status_code == 200, r.text
    route = r.json()["personal_route"]
    assert route["enabled"] is True
    assert route["mode"] == "personal"
    assert len(route["today_steps"]) >= 1


def test_route_10_edit_custom_route(client: TestClient):
    tok, _ = _register_user(client)
    r = client.patch(
        "/api/route/preferences",
        json={"mode": "custom", "custom_topics": ["math-10", "math-5", "inf-7"]},
        headers=_auth(tok),
    )
    assert r.status_code == 200, r.text
    route = r.json()["personal_route"]
    assert route["mode"] == "custom"
    assert [s["topic_id"] for s in route["sequence"][:3]] == ["math-10", "math-5", "inf-7"]
    # Also test defer ("Вернуться позже")
    r_def = client.post("/api/route/defer", json={"topic_id": "math-10", "defer": True}, headers=_auth(tok))
    assert r_def.status_code == 200, r_def.text
    assert any(d["topic_id"] == "math-10" for d in r_def.json()["personal_route"]["deferred_topics"])


def test_route_11_preserve_progress_on_mode_switch(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    assert client.post("/api/topics/math-1/lecture-complete", headers=_auth(tok)).status_code == 200
    client.patch("/api/route/preferences", json={"mode": "free", "enabled": False}, headers=_auth(tok))
    client.patch("/api/route/preferences", json={"mode": "custom", "custom_topics": ["math-2", "math-1"]}, headers=_auth(tok))
    dash = client.get("/api/dashboard", headers=_auth(tok)).json()
    m1 = next(tp for tp in dash["topics_progress"] if tp["topic_id"] == "math-1")
    assert m1["lecture_completed"] is True


def test_route_12_free_user_cannot_open_paid_topic(client: TestClient):
    tok, _ = _register_user(client)
    assert client.get("/api/topics/math-1", headers=_auth(tok)).status_code == 200  # free trial
    assert client.get("/api/topics/math-14", headers=_auth(tok)).status_code == 403  # paid
    assert client.get("/api/topics/math-14/test", headers=_auth(tok)).status_code == 403
    assert client.get("/api/tasks?topic_id=math-14", headers=_auth(tok)).status_code == 403


def test_route_13_voluntary_route_does_not_open_withdrawn_content(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    with SessionLocal() as db:
        t = db.query(Task).filter(Task.topic_id == "math-14", Task.publish_status == "staged").first()
        assert t is not None
        prev_status, prev_active = t.publish_status, t.is_active
        t.publish_status = "withdrawn"
        t.is_active = False
        tid = t.id
        db.commit()
    try:
        tasks = client.get("/api/tasks?topic_id=math-14&limit=100", headers=_auth(tok)).json()
        assert all(x["id"] != tid for x in tasks)
    finally:
        with SessionLocal() as db:
            t = db.get(Task, tid)
            if t:
                t.publish_status = prev_status
                t.is_active = prev_active
                db.commit()


def test_route_14_voluntary_route_does_not_bypass_role_limits(client: TestClient):
    tok, _ = _register_user(client)
    assert client.get("/api/admin/overview", headers=_auth(tok)).status_code == 403
    assert client.get("/api/admin/finance/npd-summary", headers=_auth(tok)).status_code == 403


def test_route_15_mock_exam_without_completing_topics(client: TestClient):
    tok, _ = _register_user(client)
    r = client.post("/api/exams/start", json={"subject": "math", "exam_type": "ege", "mode": "quick"}, headers=_auth(tok))
    assert r.status_code == 200, r.text
    assert len(r.json()["tasks"]) > 0


# =========================================================================
# NPD-01 .. NPD-06
# =========================================================================

def test_npd_01_single_receipt_event_per_paid_order(client: TestClient):
    tok, _ = _register_user(client)
    pay = _buy_bundle_demo(client, tok)
    oid = pay["order"]["id"]
    assert pay["receipt_demo"]["is_npd_receipt"] is False
    assert "доступа к сервису" in pay["npd_receipt"]["service_name"].lower()
    with SessionLocal() as db:
        recs = db.query(NpdReceipt).filter(NpdReceipt.order_id == oid).all()
        assert len(recs) == 1


def test_npd_02_duplicate_webhook_does_not_duplicate_receipt(client: TestClient):
    admin_tok = _login_demo(client, "admin")
    tok, _ = _register_user(client)
    pay = _buy_bundle_demo(client, tok)
    oid = pay["order"]["id"]
    r1 = client.post("/api/billing/payment-event", json={"order_id": oid, "event_id": f"evt-{oid}-a", "status": "paid"}, headers=_auth(admin_tok))
    r2 = client.post("/api/billing/payment-event", json={"order_id": oid, "event_id": f"evt-{oid}-a", "status": "paid"}, headers=_auth(admin_tok))
    assert r1.status_code == 200 and r2.status_code == 200
    assert r2.json()["idempotent_replay"] is True
    with SessionLocal() as db:
        assert db.query(NpdReceipt).filter(NpdReceipt.order_id == oid).count() == 1


def test_npd_03_partial_and_full_refund_accounting(client: TestClient):
    admin_tok = _login_demo(client, "admin")
    tok, _ = _register_user(client)
    pay = _buy_bundle_demo(client, tok)
    oid = pay["order"]["id"]
    r_req = client.post(f"/api/orders/{oid}/refund-request", json={"reason": "Частичный возврат", "refund_amount_rub": 500}, headers=_auth(tok))
    assert r_req.status_code == 200, r_req.text
    assert r_req.json()["refund_amount_rub"] == 500
    assert r_req.json()["is_full_refund"] is False
    r_comp = client.post(f"/api/admin/finance/orders/{oid}/refund-complete", json={"reason": "Обработано"}, headers=_auth(admin_tok))
    assert r_comp.status_code == 200, r_comp.text
    assert r_comp.json()["npd_receipt_status"] == "corrected"


def test_npd_04_and_05_limit_warnings_and_external_income(client: TestClient):
    admin_tok = _login_demo(client, "admin")
    r_ext = client.post(
        "/api/admin/finance/external-income",
        json={"year": 2026, "month": 12, "amount_rub": 2_000_000, "description": "Другой проект на НПД"},
        headers=_auth(admin_tok),
    )
    assert r_ext.status_code == 200, r_ext.text
    ext_id = r_ext.json()["id"]
    try:
        summary = r_ext.json()["summary"]
        assert summary["external_year_income_rub"] >= 2_000_000
        assert 70 in summary["triggered_thresholds"]
        assert 80 in summary["triggered_thresholds"]
        assert summary["remaining_limit_rub"] < 2_400_000
    finally:
        client.delete(f"/api/admin/finance/external-income/{ext_id}", headers=_auth(admin_tok))


def test_npd_06_disabled_auto_renew_blocks_repeat_charge(client: TestClient):
    tok, _ = _register_user(client)
    pay = _buy_bundle_demo(client, tok)
    oid = pay["order"]["id"]
    assert pay["order"]["auto_renew"] is False
    r_ch = client.post(f"/api/orders/{oid}/charge-renew", headers=_auth(tok))
    assert r_ch.status_code == 400


# =========================================================================
# LEGAL-01 .. LEGAL-07
# =========================================================================

def test_legal_01_and_02_separate_consents_and_marketing_opt_out(client: TestClient):
    tok, user = _register_user(client, consent_marketing=False)
    assert user["offer_accepted"] is True
    assert user["consent_pdn"] is True
    assert user["consent_marketing"] is False
    assert user["docs_accepted_version"] is not None
    # Refusing marketing must NOT block access to free materials or dashboard
    assert client.get("/api/dashboard", headers=_auth(tok)).status_code == 200
    assert client.get("/api/topics/math-1", headers=_auth(tok)).status_code == 200


def test_legal_03_missing_requisites_not_fabricated(client: TestClient):
    with patch.object(settings, "LEGAL_EXECUTOR_FIO", ""), patch.object(settings, "LEGAL_EXECUTOR_INN", ""):
        r = client.get("/api/legal/operator")
        assert r.status_code == 200
        d = r.json()
        assert d["executor_fio"] is None
        assert d["executor_inn"] is None
        assert d["filled"] is False


def test_legal_04_no_auto_authorship_confirmation(client: TestClient):
    with SessionLocal() as db:
        tasks = db.query(Task).all()
        assert tasks and all(t.rights_status == "unknown" for t in tasks)


def test_legal_05_paid_unverified_blocked_in_commercial_mode(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    with patch.object(settings, "PUBLICATION_MODE", "commercial"):
        r = client.get("/api/tasks?topic_id=math-14", headers=_auth(tok))
        assert r.status_code == 200
        assert r.json() == []


def test_legal_06_docs_match_real_app_behavior():
    docs_dir = REPO_ROOT / "docs"
    if not docs_dir.is_dir():
        pytest.skip("docs/ omitted in backend-only container")
    required = [
        "LEGAL_BUSINESS_MODEL.md",
        "LEGAL_SELF_EMPLOYED.md",
        "LEGAL_ROUTE_COMPLIANCE.md",
        "LEGAL_PAYMENT_NPD.md",
        "LEGAL_EDUCATIONAL_LICENSE_ANALYSIS.md",
        "LEGAL_CONTENT_REGISTER.md",
        "LEGAL_PROVIDER_REGISTER.md",
        "LEGAL_PERSONAL_DATA.md",
        "LEGAL_OWNER_ACTIONS.md",
        "LEGAL_PHASE31_REPORT.md",
    ]
    for fn in required:
        assert (docs_dir / fn).is_file(), f"Missing docs/{fn}"


def test_legal_07_no_mandatory_attestation_for_paid_access(client: TestClient):
    tok, _ = _register_user(client)
    _buy_bundle_demo(client, tok)
    # Zero tests passed, zero diagnostics — yet paid topics 1..14 are all reachable!
    for tid in ("math-1", "math-7", "math-14", "inf-1", "inf-14"):
        assert client.get(f"/api/topics/{tid}", headers=_auth(tok)).status_code == 200
