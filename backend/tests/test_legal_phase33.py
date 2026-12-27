from __future__ import annotations

import os
import secrets
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_legal_phase33.db")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-32bytes-minimum-safe")
os.environ.setdefault("ENABLE_DEMO_LOGIN", "true")
os.environ.setdefault("LLM_BASE_URL", "")
os.environ.setdefault("LLM_API_KEY", "")

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.content_governance import register_task_governance
from app.content_migration_p33 import audit_database_tasks, detect_legacy_cat_d, run_content_migration_p33
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import (
    Attempt,
    ContentVersion,
    NpdReceipt,
    Order,
    OrderRefund,
    ParentConsentRequest,
    PlatformSetting,
    RightsBasis,
    Task,
    TestSubmission,
    User,
)
from app.parent_privacy import is_parent_consent_valid

TEST_DB_PATH = Path("./test_legal_phase33.db")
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


def _register_user(client: TestClient, *, role: str = "student", age_category: str = "adult_18_plus", consent_parent: bool = False) -> tuple[str, dict]:
    suf = secrets.token_hex(4)
    r = client.post(
        "/api/auth/register",
        json={
            "name": f"Тест33 {suf}",
            "email": f"p33-{suf}@example.ru",
            "password": "Password123!",
            "role": role,
            "age_category": age_category,
            "consent_pdn": True,
            "consent_parent": consent_parent,
            "offer_accepted": True,
            "consent_marketing": False,
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["token"], r.json()["user"]


def _create_order(client: TestClient, token: str, tariff_code: str = "bundle_1m") -> dict:
    r = client.post("/api/orders", json={"tariff_code": tariff_code, "payment_method": "sbp"}, headers=_auth(token))
    assert r.status_code == 200, r.text
    return r.json()["order"]


# =========================================================================
# 1. Saved DB Tasks & Versioned Migration (NOT just fresh generators!)
# =========================================================================

def test_p33_db_01_fresh_seeded_tasks_have_zero_legacy_cat_d(client: TestClient):
    with SessionLocal() as db:
        audit = audit_database_tasks(db)
        assert audit["total_tasks"] >= 624
        assert audit["legacy_cat_d_active_count"] == 0, audit["flagged_items"]
        assert audit["by_rights_status"].get("approved", 0) == 0


def test_p33_db_02_migration_replaces_legacy_preserving_history_and_is_idempotent(client: TestClient):
    _, student = _register_user(client)
    with SessionLocal() as db:
        legacy_t = Task(
            topic_id="math-5",
            subject="math",
            exam_type="ege",
            kim_number="4, 5",
            difficulty=2,
            statement_md="В торговом центре два независимых автомата продают кофе. Вероятность того, что к вечеру кофе закончится в первом автомате, равна `0.3`, во втором — `0.4`.",
            answer="0.12",
            solution_md="P = 0.3 * 0.4 = 0.12",
            hints=["События независимы", "Перемножь вероятности", "0.3 * 0.4"],
            source="generated",
            origin="internal_template",
            rights_status="unknown",
            publish_status="staged",
            is_active=True,
        )
        db.add(legacy_t)
        db.flush()
        register_task_governance(db, legacy_t)
        legacy_id = legacy_t.id
        legacy_ver_id = legacy_t.content_version_id

        att = Attempt(user_id=student["id"], task_id=legacy_id, topic_id="math-5", user_answer="0.12", correct=True, used_hints=0)
        ts = TestSubmission(
            user_id=student["id"],
            topic_id="math-5",
            correct_count=7,
            total=9,
            score_pct=78,
            passed=True,
            details=[{"task_id": legacy_id, "correct": True}],
        )
        db.add_all([att, ts])
        db.commit()
        att_id, ts_id = att.id, ts.id

        # Dry-run MUST NOT mutate DB
        dry = run_content_migration_p33(db, dry_run=True)
        assert dry["applied"] is False
        assert dry["planned_withdraw_count"] == 1
        assert db.get(Task, legacy_id).is_active is True

        # Apply migration
        res = run_content_migration_p33(db, dry_run=False)
        assert res["applied"] is True
        assert res["withdrawn_count"] == 1
        assert res["created_count"] == 1
        assert legacy_id in res["withdrawn_task_ids"]

        # Verify old task is withdrawn (NOT deleted!) and old version marked withdrawn
        old_row = db.get(Task, legacy_id)
        assert old_row is not None
        assert old_row.is_active is False
        assert old_row.publish_status == "withdrawn"
        assert db.get(ContentVersion, legacy_ver_id).withdrawn is True

        # Verify replacement task is clean, active, staged, rights_status='unknown'
        new_row = db.get(Task, res["created_task_ids"][0])
        assert new_row is not None and new_row.is_active is True
        assert new_row.rights_status == "unknown"
        assert new_row.publish_status == "staged"
        assert new_row.template_version == "v2.1-p33"
        assert detect_legacy_cat_d(new_row.statement_md) == []

        # Verify historical attempt and test submission are 100% intact
        assert db.get(Attempt, att_id).correct is True
        assert db.get(TestSubmission, ts_id).score_pct == 78

        # Idempotent second apply does nothing
        res2 = run_content_migration_p33(db, dry_run=False)
        assert res2["withdrawn_count"] == 0 and res2["created_count"] == 0

        # Cleanup synthetic test rows
        db.delete(db.get(Attempt, att_id))
        db.delete(db.get(TestSubmission, ts_id))
        db.delete(new_row)
        db.delete(old_row)
        db.commit()


def test_p33_db_03_residual_editorial_and_lecture_files_clean():
    if not (REPO_ROOT / "backend" / "app" / "editorial").is_dir():
        pytest.skip("editorial files omitted")
    b2 = (REPO_ROOT / "backend/app/editorial/batch_02.py").read_text(encoding="utf-8").lower()
    b3 = (REPO_ROOT / "backend/app/editorial/batch_03.py").read_text(encoding="utf-8").lower()
    lo = (REPO_ROOT / "backend/app/lectures_oge_math_full.py").read_text(encoding="utf-8").lower()
    assert "лампочек с первого завода" not in b2
    assert "резервуар" not in b3
    assert "фонарик" not in lo


# =========================================================================
# 2. Scoped Batch Family Rights Approval & Safe Batch Revocation
# =========================================================================

def test_p33_scope_01_forbids_blanket_topic_approval_and_isolates_families(client: TestClient):
    admin_tok = _login_demo(client, "admin")

    # Blanket approval without explicit scope selector MUST fail with 400
    base_payload = {
        "basis_type": "self_created",
        "holder": "Тестовый Правообладатель",
        "owner_declaration_ref": "DECL-SCOPE-01",
        "creation_date": "2026-12-27",
        "source_commit": "476ba8e",
        "evidence_ref": "git:476ba8e",
        "human_contribution": "Проверка области одобрения",
        "third_party_components": ["python-stdlib (PSF)"],
        "review_date": "2026-12-27",
        "reviewer_id": "test-reviewer",
        "territory": "RU",
        "term_type": "perpetual",
        "allowed_channels": ["free_practice", "paid_practice"],
        "commercial_publish_allowed": True,
        "external_ai_allowed": False,
        "checked_template": True,
        "checked_samples": True,
        "checked_overlaps": True,
        "checked_third_party": True,
        "checked_legal_basis": True,
    }
    r_blanket = client.post("/api/admin/families/math-3/approve", json=base_payload, headers=_auth(admin_tok))
    assert r_blanket.status_code == 400

    # Insert 3 distinct tasks in math-3: famA (eligible), famB (different family), manual (excluded origin)
    with SessionLocal() as db:
        t_a = Task(
            topic_id="math-3", subject="math", exam_type="ege", kim_number="6, 7", difficulty=1,
            statement_md="Scope test famA x=1", answer="1", solution_md="1", hints=["h1", "h2", "h3"],
            source="generated", origin="internal_template", family_id="math-3:scope-a", template_version="v33-a",
            rights_status="unknown", publish_status="staged", is_active=True,
        )
        t_b = Task(
            topic_id="math-3", subject="math", exam_type="ege", kim_number="6, 7", difficulty=1,
            statement_md="Scope test famB x=2", answer="2", solution_md="2", hints=["h1", "h2", "h3"],
            source="generated", origin="internal_template", family_id="math-3:scope-b", template_version="v33-b",
            rights_status="unknown", publish_status="staged", is_active=True,
        )
        t_m = Task(
            topic_id="math-3", subject="math", exam_type="ege", kim_number="6, 7", difficulty=1,
            statement_md="Scope test manual x=3", answer="3", solution_md="3", hints=["h1", "h2", "h3"],
            source="manual", origin="staff", family_id="math-3:scope-a", template_version="v33-a",
            rights_status="unknown", publish_status="blocked", is_active=False,
        )
        db.add_all([t_a, t_b, t_m])
        db.flush()
        for t in (t_a, t_b, t_m):
            register_task_governance(db, t)
        db.commit()
        id_a, id_b, id_m = t_a.id, t_b.id, t_m.id

    try:
        # Preview shows ONLY famA generator task; excludes famB and manual/staff!
        prev = client.post(
            "/api/admin/families/math-3/approve-preview",
            json={"family_id": "math-3:scope-a", "template_version": "v33-a", "basis_type": "self_created", "allowed_channels": ["free_practice"]},
            headers=_auth(admin_tok),
        )
        assert prev.status_code == 200, prev.text
        pdata = prev.json()
        assert pdata["affected_count"] == 1
        assert pdata["affected_items"][0]["task_id"] == id_a
        assert pdata["excluded_count"] >= 2

        # Scoped approve ONLY updates famA task
        p_ok = {**base_payload, "family_id": "math-3:scope-a", "template_version": "v33-a"}
        res_ok = client.post("/api/admin/families/math-3/approve", json=p_ok, headers=_auth(admin_tok))
        assert res_ok.status_code == 200, res_ok.text
        basis_id = res_ok.json()["rights_basis_id"]
        assert res_ok.json()["updated_task_ids"] == [id_a]

        with SessionLocal() as db:
            assert db.get(Task, id_a).rights_status == "approved"
            assert db.get(Task, id_b).rights_status == "unknown"
            assert db.get(Task, id_m).rights_status == "unknown"
            rb = db.get(RightsBasis, basis_id)
            assert db.get(Task, id_a).content_version_id in (rb.approved_version_ids or [])

        # Safe batch revoke revokes ONLY basis_id
        rev = client.post(f"/api/admin/rights-batches/{basis_id}/revoke", json={"reason": "Тестовый отзыв пакета"}, headers=_auth(admin_tok))
        assert rev.status_code == 200, rev.text
        assert rev.json()["revoked_task_ids"] == [id_a]
        with SessionLocal() as db:
            assert db.get(Task, id_a).rights_status == "revoked"
            assert db.get(Task, id_a).commercial_publish_allowed is False
            assert db.get(Task, id_b).rights_status == "unknown"
    finally:
        with SessionLocal() as db:
            for tid in (id_a, id_b, id_m):
                row = db.get(Task, tid)
                if row:
                    db.delete(row)
            db.commit()


# =========================================================================
# 3. Parent Consent Commercial Delivery, OTP Verification & Enforcement
# =========================================================================

def test_p33_consent_01_commercial_blocks_demo_and_unconfigured_smtp_and_enforces_ops(client: TestClient):
    s_tok, student = _register_user(client, role="student", age_category="under_14", consent_parent=True)
    p_tok, parent = _register_user(client, role="parent")

    # 1. Commercial mode rejects demo_test request
    with patch.object(settings, "PUBLICATION_MODE", "commercial"):
        r_demo = client.post("/api/parent-consent/request", json={"parent_email": "mom@example.ru", "delivery_mode": "demo_test"}, headers=_auth(s_tok))
        assert r_demo.status_code == 400

        # 2. Without SMTP configured, commercial email request returns 503 (never fakes verification!)
        with patch.object(settings, "SMTP_HOST", ""), patch.object(settings, "SMTP_FROM", ""):
            r_nosmtp = client.post("/api/parent-consent/request", json={"parent_email": "mom@example.ru", "delivery_mode": "email"}, headers=_auth(s_tok))
            assert r_nosmtp.status_code == 503

        # 3. Operational enforcement BEFORE consent verified: parent link, tutor chat, orders blocked!
        r_link_block = client.post("/api/parent/link", json={"invite_code": student["invite_code"]}, headers=_auth(p_tok))
        assert r_link_block.status_code == 403
        r_tutor_block = client.post("/api/tutor/chat", json={"subject": "math", "message": "Привет!"}, headers=_auth(s_tok))
        assert r_tutor_block.status_code == 403

        # 4. With SMTP configured & mocked delivery, initiator does NOT receive token or confirm_url!
        captured: dict[str, str] = {}

        def fake_send(**kwargs):
            captured.update(kwargs)
            return True

        with patch.object(settings, "SMTP_HOST", "smtp.example.ru"), patch.object(settings, "SMTP_FROM", "no-reply@example.ru"), patch("app.routers.parent.send_parent_consent_email", side_effect=fake_send):
            r_sent = client.post("/api/parent-consent/request", json={"parent_email": "mom@example.ru", "delivery_mode": "email"}, headers=_auth(s_tok))
            assert r_sent.status_code == 200, r_sent.text
            assert "token" not in r_sent.json()["request"]
            assert "confirm_url" not in r_sent.json()["request"]
            assert r_sent.json()["delivery_status"] == "sent"

        # Status endpoint also must NOT leak token in commercial mode
        st = client.get("/api/parent-consent/status", headers=_auth(s_tok)).json()
        assert all("token" not in x for x in st["requests"])

        tok = captured["confirm_url"].split("token=")[1]
        otp = captured["verification_code"]

        # Two client booleans alone (without OTP email verification) MUST fail!
        r_two_bools = client.post(
            f"/api/parent-consent/{tok}/confirm",
            json={"email_confirmed": True, "authority_confirmed": True, "parent_name": "Мама Тест"},
        )
        assert r_two_bools.status_code == 400

        # Verify email OTP separately
        r_otp = client.post(f"/api/parent-consent/{tok}/verify-email", json={"verification_code": otp})
        assert r_otp.status_code == 200, r_otp.text

        # Confirm bound to WRONG student_id -> rejected 400
        r_wrong_st = client.post(
            f"/api/parent-consent/{tok}/confirm",
            json={"email_confirmed": True, "authority_confirmed": True, "parent_name": "Мама Тест", "student_id": student["id"] + 999},
        )
        assert r_wrong_st.status_code == 400

        # Confirm bound to exact student & version -> commercial_valid == True!
        r_ok = client.post(
            f"/api/parent-consent/{tok}/confirm",
            json={
                "email_confirmed": True,
                "authority_confirmed": True,
                "authority_basis": "parent",
                "parent_name": "Мама Тест",
                "student_id": student["id"],
                "consent_version": settings.LEGAL_DOCS_VERSION,
            },
        )
        assert r_ok.status_code == 200, r_ok.text
        assert r_ok.json()["commercial_valid"] is True

        # Now operational checks succeed!
        assert client.post("/api/parent/link", json={"invite_code": student["invite_code"]}, headers=_auth(p_tok)).status_code == 200
        r_ord = client.post("/api/orders", json={"tariff_code": "bundle_1m", "payment_method": "sbp", "beneficiary_id": student["id"]}, headers=_auth(p_tok))
        assert r_ord.status_code == 200, r_ord.text


# =========================================================================
# 4. NPD 422-ФЗ Art. 8 Part 3 — Original-Period Refunds & Status Loss
# =========================================================================

def test_p33_npd_01_art8_part3_all_refund_scenarios(client: TestClient):
    admin_tok = _login_demo(client, "admin")
    u_tok, _ = _register_user(client)

    # Scenario: 14 300 ₽ paid Dec 2026 -> 10 000 ₽ refunded Jan 2027
    ord_1 = _create_order(client, u_tok, "bundle_12m")
    assert ord_1["final_price_rub"] == 14300
    assert client.post(
        "/api/billing/payment-event",
        json={"order_id": ord_1["id"], "event_id": f"p33-dec-{ord_1['id']}", "status": "paid", "payment_env": "production", "occurred_at": "2026-12-15T10:00:00Z"},
        headers=_auth(admin_tok),
    ).status_code == 200

    # Partial refund 10 000 ₽ in Jan 2027 (+ duplicate replay ignored!)
    r_ref1 = client.post(
        "/api/billing/payment-event",
        json={"order_id": ord_1["id"], "event_id": f"p33-jan-{ord_1['id']}", "status": "refunded", "payment_env": "production", "refund_amount_rub": 10000, "occurred_at": "2027-01-10T10:00:00Z"},
        headers=_auth(admin_tok),
    )
    assert r_ref1.status_code == 200
    ref1_id = r_ref1.json()["refund_id"]
    r_dup = client.post(
        "/api/billing/payment-event",
        json={"order_id": ord_1["id"], "event_id": f"p33-jan-{ord_1['id']}", "status": "refunded", "payment_env": "production", "refund_amount_rub": 10000, "occurred_at": "2027-01-10T10:00:00Z"},
        headers=_auth(admin_tok),
    )
    assert r_dup.json()["idempotent_replay"] is True

    # Check exact 422-ФЗ art. 8 part 3 split (use isolated year 2036/2037? No, verify delta against exact example!)
    dec26 = client.get("/api/admin/finance/npd-summary?year=2026&month=12", headers=_auth(admin_tok)).json()
    jan27 = client.get("/api/admin/finance/npd-summary?year=2027&month=1", headers=_auth(admin_tok)).json()
    assert dec26["npd_income"]["month_net_rub"] == 4300
    assert dec26["npd_income"]["month_refund_adjustments_rub"] == 10000
    assert dec26["cash_flow"]["month_net_rub"] == 14300
    assert jan27["npd_income"]["month_refund_adjustments_rub"] == 0
    assert jan27["cash_flow"]["month_outflow_rub"] == 10000
    assert jan27["cash_flow"]["cross_year_refund_outflows_rub"] == 10000

    # Cancel refund -> Dec 2026 NPD income restores to 14 300 ₽!
    r_can = client.post(f"/api/admin/finance/refunds/{ref1_id}/cancel", json={"reason": "Банк отклонил возврат"}, headers=_auth(admin_tok))
    assert r_can.status_code == 200, r_can.text
    dec26_restored = client.get("/api/admin/finance/npd-summary?year=2026&month=12", headers=_auth(admin_tok)).json()
    assert dec26_restored["npd_income"]["month_net_rub"] == 14300
    assert dec26_restored["npd_income"]["month_refund_adjustments_rub"] == 0


def test_p33_npd_02_same_month_next_month_multi_partial_and_status_loss(client: TestClient):
    admin_tok = _login_demo(client, "admin")
    u_tok, _ = _register_user(client)

    # Same-month + next-month + full-after-partial refunds in year 2034
    ord_a = _create_order(client, u_tok, "bundle_3m")  # 4020
    assert client.post(
        "/api/billing/payment-event",
        json={"order_id": ord_a["id"], "event_id": f"p33-2034-mar-{ord_a['id']}", "status": "paid", "payment_env": "production", "occurred_at": "2034-03-05T10:00:00Z"},
        headers=_auth(admin_tok),
    ).status_code == 200
    # Partial 1000 in same month (March)
    client.post(
        "/api/billing/payment-event",
        json={"order_id": ord_a["id"], "event_id": f"p33-2034-r1-{ord_a['id']}", "status": "refunded", "payment_env": "production", "refund_amount_rub": 1000, "occurred_at": "2034-03-20T10:00:00Z"},
        headers=_auth(admin_tok),
    )
    # Remaining 3020 in next month (April) -> full refund!
    r_full = client.post(
        "/api/billing/payment-event",
        json={"order_id": ord_a["id"], "event_id": f"p33-2034-r2-{ord_a['id']}", "status": "refunded", "payment_env": "production", "refund_amount_rub": 3020, "occurred_at": "2034-04-10T10:00:00Z"},
        headers=_auth(admin_tok),
    )
    assert r_full.json()["is_full_refund"] is True
    assert r_full.json()["npd_receipt_status"] == "cancelled"

    mar = client.get("/api/admin/finance/npd-summary?year=2034&month=3", headers=_auth(admin_tok)).json()
    apr = client.get("/api/admin/finance/npd-summary?year=2034&month=4", headers=_auth(admin_tok)).json()
    assert mar["npd_income"]["month_net_rub"] == 0
    assert mar["npd_income"]["month_refund_adjustments_rub"] == 4020
    assert apr["npd_income"]["month_refund_adjustments_rub"] == 0
    assert apr["cash_flow"]["month_outflow_rub"] == 3020

    # NPD status loss MUST NOT auto-restore even after refund drops income below 2 400 000!
    r_ext = client.post(
        "/api/admin/finance/external-income",
        json={"year": 2035, "month": 6, "amount_rub": 2_500_000, "description": "Превышение лимита"},
        headers=_auth(admin_tok),
    )
    assert r_ext.status_code == 200
    ext_id = r_ext.json()["id"]
    s_over = client.get("/api/admin/finance/npd-summary?year=2035&month=6", headers=_auth(admin_tok)).json()
    assert s_over["npd_status_lost"] is True

    # Removing/reducing income below limit MUST keep npd_status_lost == True!
    client.delete(f"/api/admin/finance/external-income/{ext_id}", headers=_auth(admin_tok))
    s_after = client.get("/api/admin/finance/npd-summary?year=2035&month=6", headers=_auth(admin_tok)).json()
    assert s_after["npd_status_lost"] is True

    # Manual admin reset restores clean test state
    client.post("/api/admin/finance/npd-status-lost", json={"lost": False, "year": 2035, "reason": "Очистка после автотеста"}, headers=_auth(admin_tok))


@pytest.mark.parametrize("provider", ["vk", "yandex"])
def test_id_without_email(client, monkeypatch, provider):
    import httpx
    from urllib.parse import parse_qs, urlsplit
    from app.routers import social

    origin = "https://school.example"
    for field, value in dict(PUBLICATION_MODE="commercial", PUBLIC_BASE_URL=origin, VK_CLIENT_ID="123",
                             YANDEX_CLIENT_ID="123", YANDEX_CLIENT_SECRET="test-key").items():
        monkeypatch.setattr(settings, field, value)
    real_client = httpx.Client

    def upstream(req):
        if req.url.host == "login.yandex.ru":
            assert req.headers["authorization"] == "OAuth test-access"
            return httpx.Response(200, json={"id": "42", "client_id": "123"})
        fields = parse_qs(req.content.decode())
        assert fields["code"] == ["test"] and len(fields["code_verifier"][0]) >= 43
        if provider == "vk":
            assert fields["device_id"] == ["device"]
        return httpx.Response(200, json={"access_token": "test-access", "user_id": 42, "state": fields.get("state", [""])[0]})

    monkeypatch.setattr(social.httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(upstream)))
    base = origin + "/api/auth/id/"
    def begin():
        r = client.get(base + provider + "/start", follow_redirects=False)
        q = parse_qs(urlsplit(r.headers["location"]).query)
        assert q["code_challenge_method"] == ["S256"] and "email" not in str(q)
        uri = q["redirect_uri"][0]
        args = dict(code="test", device_id="device", state=q["state"][0])
        assert "error" in client.get(uri, params=dict(args, state="wrong"), follow_redirects=False).headers["location"]
        assert "ready" in client.get(uri, params=args, follow_redirects=False).headers["location"]
        assert "error" in client.get(uri, params=args, follow_redirects=False).headers["location"]

    def finish(data=None):
        return client.post(base + "finish", json=data, headers={"Origin": origin})

    assert client.get(base + "options").json()["demo"] is False
    begin()
    assert finish().json()["registration"]
    assert client.post(base + "finish", headers={"Origin": "https://other.example"}).status_code == 403
    form = dict(name="Тест", role="student", consent_pdn=True, offer_accepted=True,
                offer_version=settings.LEGAL_DOCS_VERSION)
    assert finish(form).status_code == 400
    assert finish(dict(form, age_category="under_14")).status_code == 403
    form.update(age_category="age_14_17")
    assert finish(dict(form, role="parent")).status_code == 400
    assert finish(dict(form, consent_pdn=False)).status_code == 400
    assert finish(dict(form, offer_accepted=False)).status_code == 400
    r = finish(form)
    assert r.status_code == 200, r.text
    user = r.json()["user"]
    assert user["email"] is None and user["login_provider"] == provider
    assert user["parent_consent_status"] == "not_required" and not user["parent_stats_enabled"]
    headers = _auth(r.json()["token"])
    assert client.post("/api/orders", headers=headers, json={"tariff_code": "bundle_1m", "payment_method": "sbp"}).status_code == 403
    assert client.post("/api/parent-consent/request", headers=headers, json={"parent_email":"test@example.ru"}).status_code == 403
    assert finish().status_code == 401
    begin()
    assert finish().json()["user"]["id"] == user["id"]


def test_support_without_mail(client):
    r = client.post("/api/leads", json={"kind":"support", "contact":"VK test", "message":"Тестовый вопрос"})
    assert r.status_code == 200
