from __future__ import annotations

import os
import random
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_legal_phase32.db")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-32bytes-minimum-safe")
os.environ.setdefault("ENABLE_DEMO_LOGIN", "true")
os.environ.setdefault("LLM_BASE_URL", "")
os.environ.setdefault("LLM_API_KEY", "")

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.generators import _dispatch_generate
from app.generators_subfamilies import CONTROL_EXTRA_FAMILIES, SUBFAMILY_GENERATORS
from app.helpers import _notify_linked_parents
from app.main import app
from app.models import Notification, NpdReceipt, Order, OrderRefund, ParentConsentRequest, Task, User, utcnow
from app.parent_privacy import is_parent_consent_valid
from app.schemas import TARIFFS

TEST_DB_PATH = Path("./test_legal_phase32.db")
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


def _register_user(
    client: TestClient,
    *,
    role: str = "student",
    age_category: str = "adult_18_plus",
    consent_parent: bool = False,
) -> tuple[str, dict]:
    suf = secrets.token_hex(4)
    r = client.post(
        "/api/auth/register",
        json={
            "name": f"Тест32 {suf}",
            "email": f"p32-{suf}@example.ru",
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
# 1. Parent / Legal Representative Confirmation State Machine
# =========================================================================

def test_p32_consent_01_register_never_auto_confirms(client: TestClient):
    tok, user = _register_user(client, age_category="under_14", consent_parent=True)
    assert user["parent_confirmed_at"] is None
    assert user["parent_consent_status"] == "pending"
    # Updating consent_parent via PATCH /api/profile also must NOT auto-verify
    r = client.patch("/api/profile", json={"consent_parent": True}, headers=_auth(tok))
    assert r.status_code == 200, r.text
    assert r.json()["user"]["parent_confirmed_at"] is None
    assert r.json()["user"]["parent_consent_status"] == "pending"


def test_p32_consent_02_adult_not_required(client: TestClient):
    _, user = _register_user(client, age_category="adult_18_plus")
    assert user["parent_consent_status"] == "not_required"
    assert user["parent_confirmed_at"] is None


def test_p32_consent_03_confirm_requires_both_flags_and_blocks_demo_in_commercial(client: TestClient):
    tok, user = _register_user(client, age_category="under_14", consent_parent=True)
    req_res = client.post(
        "/api/parent-consent/request",
        json={"parent_email": "parent-verify@example.ru", "delivery_mode": "demo_test"},
        headers=_auth(tok),
    )
    assert req_res.status_code == 200, req_res.text
    pc_tok = req_res.json()["request"]["token"]
    assert req_res.json()["request"]["status"] == "pending"

    # Public page data works without auth
    pub = client.get(f"/api/parent-consent/{pc_tok}")
    assert pub.status_code == 200, pub.text
    assert pub.json()["demo_warning"] is not None

    # Missing email_confirmed or authority_confirmed must fail
    bad1 = client.post(f"/api/parent-consent/{pc_tok}/confirm", json={"email_confirmed": False, "authority_confirmed": True})
    bad2 = client.post(f"/api/parent-consent/{pc_tok}/confirm", json={"email_confirmed": True, "authority_confirmed": False})
    assert bad1.status_code == 400 and bad2.status_code == 400

    # Confirming both succeeds in demo_test mode, but commercial_valid MUST be False!
    ok = client.post(
        f"/api/parent-consent/{pc_tok}/confirm",
        json={"email_confirmed": True, "authority_confirmed": True, "authority_basis": "parent", "parent_name": "Родитель Тест"},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["parent_consent_status"] == "verified"
    assert ok.json()["commercial_valid"] is False

    with SessionLocal() as db:
        u_db = db.get(User, user["id"])
        assert is_parent_consent_valid(db, u_db, commercial_mode=False) is True
        assert is_parent_consent_valid(db, u_db, commercial_mode=True) is False

    # Revoke clears parent_confirmed_at and sets revoked
    rev = client.post("/api/parent-consent/revoke", json={"reason": "Тестовый отзыв"}, headers=_auth(tok))
    assert rev.status_code == 200, rev.text
    assert rev.json()["parent_consent_status"] == "revoked"
    assert rev.json()["parent_confirmed_at"] is None


def test_p32_consent_04_reject_and_expire_transitions(client: TestClient):
    tok, _ = _register_user(client, age_category="age_14_17", consent_parent=False)
    r1 = client.post("/api/parent-consent/request", json={"parent_email": "p-rej@example.ru", "delivery_mode": "demo_test"}, headers=_auth(tok))
    t1 = r1.json()["request"]["token"]
    rej = client.post(f"/api/parent-consent/{t1}/reject", json={"reason": "Отказ"})
    assert rej.status_code == 200 and rej.json()["parent_consent_status"] == "rejected"

    r2 = client.post("/api/parent-consent/request", json={"parent_email": "p-exp@example.ru", "delivery_mode": "demo_test"}, headers=_auth(tok))
    t2 = r2.json()["request"]["token"]
    with SessionLocal() as db:
        row = db.query(ParentConsentRequest).filter(ParentConsentRequest.token == t2).first()
        row.expires_at = utcnow() - timedelta(hours=2)
        db.commit()
    st = client.get(f"/api/parent-consent/{t2}")
    assert st.status_code == 200 and st.json()["request"]["status"] == "expired"
    conf = client.post(f"/api/parent-consent/{t2}/confirm", json={"email_confirmed": True, "authority_confirmed": True})
    assert conf.status_code == 410


# =========================================================================
# 2. Unified Parent Cabinet Privacy Projection
# =========================================================================

def test_p32_privacy_01_link_children_notifications_and_revoke(client: TestClient):
    s_tok, student = _register_user(client, role="student")
    p_tok, parent = _register_user(client, role="parent")

    # Student completes lecture and disables parent stats BEFORE linking
    assert client.post("/api/topics/math-1/lecture-complete", headers=_auth(s_tok)).status_code == 200
    assert client.patch("/api/profile", json={"parent_stats_enabled": False}, headers=_auth(s_tok)).status_code == 200

    # Initial link MUST hide stats and weak_topics!
    lnk = client.post("/api/parent/link", json={"invite_code": student["invite_code"]}, headers=_auth(p_tok))
    assert lnk.status_code == 200, lnk.text
    child_view = lnk.json()["child"]
    assert child_view["stats_enabled"] is False
    assert child_view["stats"]["solved_total"] == 0
    assert child_view["stats"]["streak_days"] == 0
    assert child_view["weak_topics"] == []

    # Re-link returns same masked projection
    relnk = client.post("/api/parent/link", json={"invite_code": student["invite_code"]}, headers=_auth(p_tok))
    assert relnk.status_code == 200
    assert relnk.json()["child"]["stats_enabled"] is False
    assert relnk.json()["child"]["stats"]["streak_days"] == 0

    # GET /api/parent/children also hides full analytics
    kids = client.get("/api/parent/children", headers=_auth(p_tok)).json()["children"]
    assert len(kids) == 1
    assert kids[0]["stats_enabled"] is False
    assert kids[0]["weekly_dynamics"] == []
    assert kids[0]["topics_progress"] == []

    # _notify_linked_parents MUST NOT create notifications when parent_stats_enabled=False
    with SessionLocal() as db:
        before_cnt = db.query(Notification).filter(Notification.user_id == parent["id"]).count()
        child_db = db.get(User, student["id"])
        _notify_linked_parents(db, child_db, "test_passed", "Скрытое уведомление", "Не должно уйти")
        db.commit()
        after_cnt = db.query(Notification).filter(Notification.user_id == parent["id"]).count()
        assert after_cnt == before_cnt

    # Re-enable stats -> notification works, then revoke link -> access immediately terminated
    assert client.patch("/api/profile", json={"parent_stats_enabled": True}, headers=_auth(s_tok)).status_code == 200
    kids_on = client.get("/api/parent/children", headers=_auth(p_tok)).json()["children"]
    assert kids_on[0]["stats_enabled"] is True

    del_res = client.delete(f"/api/parent/children/{student['id']}", headers=_auth(p_tok))
    assert del_res.status_code == 200
    assert client.get("/api/parent/children", headers=_auth(p_tok)).json()["children"] == []


# =========================================================================
# 3. NPD Finances: Environment Separation, Multi-Refund & Moscow TZ
# =========================================================================

def test_p32_npd_01_demo_sandbox_isolated_from_production_and_multi_refunds(client: TestClient):
    admin_tok = _login_demo(client, "admin")
    u_tok, _ = _register_user(client)

    # Demo order confirmed via confirm-demo MUST NOT affect real production income
    base_sum = client.get("/api/admin/finance/npd-summary?year=2031&month=1", headers=_auth(admin_tok)).json()
    demo_ord = _create_order(client, u_tok)
    demo_pay = client.post(f"/api/orders/{demo_ord['id']}/confirm-demo", headers=_auth(u_tok))
    assert demo_pay.status_code == 200
    assert demo_pay.json()["order"]["payment_env"] == "demo"

    # Sandbox order MUST NOT affect real production income
    sb_ord = _create_order(client, u_tok)
    sb_ev = client.post(
        "/api/billing/payment-event",
        json={"order_id": sb_ord["id"], "event_id": f"sb-{sb_ord['id']}", "status": "paid", "payment_env": "sandbox", "occurred_at": "2031-01-10T12:00:00Z"},
        headers=_auth(admin_tok),
    )
    assert sb_ev.status_code == 200

    # Failed production payment MUST NOT count in income or create receipt
    fail_ord = _create_order(client, u_tok)
    fail_ev = client.post(
        "/api/billing/payment-event",
        json={"order_id": fail_ord["id"], "event_id": f"fail-{fail_ord['id']}", "status": "failed", "payment_env": "production"},
        headers=_auth(admin_tok),
    )
    assert fail_ev.status_code == 200 and fail_ev.json()["receipt_created"] is False

    # Moscow TZ rollover test: 2030-12-31T22:30:00Z == 2031-01-01T01:30:00+03:00 (counts in 2031, NOT 2030!)
    msk_ord = _create_order(client, u_tok)
    msk_price = int(msk_ord["final_price_rub"])
    ev_paid = client.post(
        "/api/billing/payment-event",
        json={"order_id": msk_ord["id"], "event_id": f"msk-{msk_ord['id']}", "status": "paid", "payment_env": "production", "occurred_at": "2030-12-31T22:30:00Z"},
        headers=_auth(admin_tok),
    )
    assert ev_paid.status_code == 200
    # Duplicate webhook is strictly idempotent
    ev_dup = client.post(
        "/api/billing/payment-event",
        json={"order_id": msk_ord["id"], "event_id": f"msk-{msk_ord['id']}", "status": "paid", "payment_env": "production"},
        headers=_auth(admin_tok),
    )
    assert ev_dup.status_code == 200 and ev_dup.json()["idempotent_replay"] is True

    s2030 = client.get("/api/admin/finance/npd-summary?year=2030&month=12", headers=_auth(admin_tok)).json()
    s2031 = client.get("/api/admin/finance/npd-summary?year=2031&month=1", headers=_auth(admin_tok)).json()
    assert s2030["platform_year_income_rub"] == 0
    assert s2031["platform_year_income_rub"] == base_sum["platform_year_income_rub"] + msk_price
    assert s2031["environment_scope"] == "production_only"
    assert "UTC+3" in s2031["timezone"]
    assert "не является официальными данными фнс" in s2031["official_fns_disclaimer"].lower()
    assert s2031["sandbox_summary"]["payments_count"] >= 1

    # Multiple partial refunds + full-after-partial refund -> receipt becomes cancelled
    r_p1 = client.post(
        "/api/billing/payment-event",
        json={"order_id": msk_ord["id"], "event_id": f"ref1-{msk_ord['id']}", "status": "refunded", "payment_env": "production", "refund_amount_rub": 300, "occurred_at": "2031-01-15T10:00:00Z"},
        headers=_auth(admin_tok),
    )
    assert r_p1.status_code == 200 and r_p1.json()["npd_receipt_status"] == "corrected"
    r_p2 = client.post(
        "/api/billing/payment-event",
        json={"order_id": msk_ord["id"], "event_id": f"ref2-{msk_ord['id']}", "status": "refunded", "payment_env": "production", "refund_amount_rub": 200, "occurred_at": "2031-01-16T10:00:00Z"},
        headers=_auth(admin_tok),
    )
    assert r_p2.status_code == 200 and r_p2.json()["total_refunded_rub"] == 500
    assert r_p2.json()["npd_receipt_status"] == "corrected"

    # Cross-year final refund (remaining balance in 2032)
    r_final = client.post(
        "/api/billing/payment-event",
        json={"order_id": msk_ord["id"], "event_id": f"ref3-{msk_ord['id']}", "status": "refunded", "payment_env": "production", "refund_amount_rub": msk_price - 500, "occurred_at": "2032-02-01T10:00:00Z"},
        headers=_auth(admin_tok),
    )
    assert r_final.status_code == 200
    assert r_final.json()["is_full_refund"] is True
    assert r_final.json()["npd_receipt_status"] == "cancelled"

    s2032 = client.get("/api/admin/finance/npd-summary?year=2032&month=2", headers=_auth(admin_tok)).json()
    assert s2032["cross_year_refunds_rub"] >= msk_price - 500

    with SessionLocal() as db:
        assert db.query(OrderRefund).filter(OrderRefund.order_id == msk_ord["id"]).count() == 3


# =========================================================================
# 4. Expanded Legal Docs & landing.js Alignment (NOT a substitute for legal review)
# =========================================================================

def test_p32_legal_01_expanded_docs_and_landing_alignment():
    site_dir = REPO_ROOT / "site"
    docs_dir = REPO_ROOT / "docs"
    if not site_dir.is_dir() or not docs_dir.is_dir():
        pytest.skip("site/ or docs/ omitted in backend-only container")

    landing = (site_dir / "landing.js").read_text(encoding="utf-8")
    assert "Разовая оплата выбранного периода. Автоматических списаний нет." in landing
    assert "Отмена в один клик" not in landing or "S.autoRenewEnabled?" in landing

    # Verify tariff prices & limits in TARIFFS match landing text
    for t in TARIFFS:
        price_fmt = str(t["price_rub"])
        price_spaced = f"{t['price_rub']:,}".replace(",", " ")
        assert (price_fmt in landing) or (price_spaced in landing), f"Tariff price {price_fmt} missing in landing.js"

    # Verify key legal docs contain aligned terms & version & no 20% refund cap
    offer = (docs_dir / "LEGAL_OFFER_DRAFT.md").read_text(encoding="utf-8") if (docs_dir / "LEGAL_OFFER_DRAFT.md").exists() else ""
    payment = (docs_dir / "LEGAL_PAYMENT_NPD.md").read_text(encoding="utf-8")
    providers = (docs_dir / "LEGAL_PROVIDER_REGISTER.md").read_text(encoding="utf-8")
    biz = (docs_dir / "LEGAL_BUSINESS_MODEL.md").read_text(encoding="utf-8")
    assert "422-ФЗ" in biz and "273-ФЗ" in biz
    assert "разовая оплата" in payment.lower()
    assert "20%" in payment  # explicitly states no 20% cap
    assert "yandex" in providers.lower() and "deepseek" in providers.lower()
    if offer:
        assert "рекомендательн" in offer.lower()


# =========================================================================
# 5. Custom Route Isolation
# =========================================================================

def test_p32_route_custom_only_selected_topics(client: TestClient):
    tok, _ = _register_user(client)
    # Start from scratch (empty custom route)
    r_empty = client.patch("/api/route/preferences", json={"mode": "custom", "enabled": True, "custom_topics": []}, headers=_auth(tok))
    assert r_empty.status_code == 200, r_empty.text
    rt0 = r_empty.json()["personal_route"]
    assert rt0["mode"] == "custom"
    assert rt0["custom_topics"] == []
    assert rt0["sequence"] == []
    assert rt0["today_steps"] == []
    # General catalog stays open
    assert len(client.get("/api/topics", headers=_auth(tok)).json()) >= 52

    # Add 3 arbitrary topics in custom order -> sequence MUST contain ONLY those 3
    r_add = client.patch("/api/route/preferences", json={"mode": "custom", "enabled": True, "custom_topics": ["math-10", "inf-7", "oge-math-2"]}, headers=_auth(tok))
    assert r_add.status_code == 200
    rt1 = r_add.json()["personal_route"]
    assert [s["topic_id"] for s in rt1["sequence"]] == ["math-10", "inf-7", "oge-math-2"]

    # Switch to free -> personal -> custom: custom list is preserved
    client.patch("/api/route/preferences", json={"mode": "free", "enabled": False}, headers=_auth(tok))
    client.patch("/api/route/preferences", json={"mode": "personal", "enabled": True}, headers=_auth(tok))
    r_back = client.patch("/api/route/preferences", json={"mode": "custom", "enabled": True}, headers=_auth(tok))
    assert [s["topic_id"] for s in r_back.json()["personal_route"]["sequence"]] == ["math-10", "inf-7", "oge-math-2"]


# =========================================================================
# 6. Provenance Rewrites & License Notices
# =========================================================================

def test_p32_rewritten_category_d_generators_clean():
    banned = [
        "автомата продают кофе",
        "кофе закончится",
        "два стрелка независимо",
        "в партии из",
        "фонариков",
        "батареек",
        "билетов",
        "резервуар",
        "стоимость поездки",
        "первый цех производит",
        "лампочек с первого завода",
    ]
    for seed in range(1, 15):
        rng = random.Random(seed * 79)
        for tid, d in [("math-5", 1), ("math-5", 2), ("math-5", 3), ("oge-math-5", 1), ("oge-math-5", 2), ("oge-math-8", 3), ("math-9", 2)]:
            t = _dispatch_generate(tid, d, rng)
            st = t["statement_md"].lower()
            assert len(t.get("hints") or []) >= 3
            for kw in banned:
                assert kw not in st, f"Old Category D phrase '{kw}' still in {tid}:d{d}"
        for key in ("math-5:d3", "oge-math-5:d1"):
            if key in SUBFAMILY_GENERATORS:
                t = SUBFAMILY_GENERATORS[key](rng)
                for kw in banned:
                    assert kw not in t["statement_md"].lower(), f"Old phrase '{kw}' in sub {key}"
        for key in ("math-5:d1",):
            if key in CONTROL_EXTRA_FAMILIES:
                t = CONTROL_EXTRA_FAMILIES[key](rng)
                for kw in banned:
                    assert kw not in t["statement_md"].lower(), f"Old phrase '{kw}' in cx {key}"


def test_p32_licenses_and_reports_exist():
    if not (REPO_ROOT / "site").is_dir() or not (REPO_ROOT / "docs").is_dir():
        pytest.skip("site/ or docs/ omitted in backend-only container")

    katex_lic = (REPO_ROOT / "site/app/vendor/katex/LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in katex_lic and "Khan Academy" in katex_lic
    assert "SIL OPEN FONT LICENSE" not in katex_lic

    for fam in ("manrope", "unbounded", "jetbrains-mono"):
        ofl = (REPO_ROOT / f"site/vendor/fonts/{fam}/OFL.txt").read_text(encoding="utf-8")
        assert "SIL OPEN FONT LICENSE Version 1.1" in ofl

    notices = (REPO_ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "MIT" in notices and "LGPL-3.0" in notices and "OFL-1.1" in notices

    for doc in (
        "CONTENT_PROVENANCE_FULL.md",
        "CONTENT_SIMILARITY_REPORT.md",
        "CONTENT_REWRITTEN_REPORT.md",
        "CONTENT_OWNER_REVIEW.md",
        "LEGAL_PHASE32_REPORT.md",
    ):
        assert (REPO_ROOT / "docs" / doc).is_file(), f"Missing docs/{doc}"
