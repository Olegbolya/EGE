from __future__ import annotations

import base64
import os
import secrets
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_legal_phase3.db")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-32bytes-minimum-safe")
os.environ.setdefault("ENABLE_DEMO_LOGIN", "true")
os.environ.setdefault("LLM_BASE_URL", "")
os.environ.setdefault("LLM_API_KEY", "")

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.content_governance import (
    VALID_LEGAL_BASES,
    validate_rights_basis_fields,
)
from app.database import Base, SessionLocal, engine
from app.llm_gateway import (
    ask_mascot,
    build_llm_headers,
    check_part2_solution,
    extract_text_from_image_b64,
)
from app.main import app
from app.models import AuditEvent, Order, RightsBasis, Subscription, Task, User
from app.security import anonymize_text, detect_personal_data_markers
from app.tts_service import SPEECHKIT_PROVIDER_TERMS

TEST_DB_PATH = Path("./test_legal_phase3.db")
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


def test_nine_legal_bases_and_self_created_without_agreement():
    expected = {
        "self_created",
        "editorial_rework",
        "employee_work",
        "commissioned_work",
        "licensed_content",
        "ai_assisted",
        "unprotected_method",
        "public_domain",
        "statutory_exception",
        "unknown",
    }
    assert VALID_LEGAL_BASES == expected

    # self_created MUST succeed without agreement_ref when declaration fields are provided
    ok, reason, norm = validate_rights_basis_fields(
        basis_type="self_created",
        agreement_ref=None,
        owner_declaration_ref="DECL-2026-0001",
        creation_date="2026-12-27",
        source_commit="937476e",
        evidence_ref="docs/LEGAL_OWNER_DECLARATION_DRAFT.md",
        human_contribution="Авторская формулировка методики и условий",
        review_date="2026-12-27",
        reviewer_id="owner-check",
    )
    assert ok is True, reason
    assert norm == "self_created"

    # self_created fails if any mandatory field is missing
    ok_bad, _, _ = validate_rights_basis_fields(
        basis_type="self_created",
        agreement_ref=None,
        owner_declaration_ref="DECL-2026-0001",
    )
    assert ok_bad is False

    # Contract-based types reject INTERNAL-TEMPLATE-2026 placeholder
    for contract_type in ("employee_work", "commissioned_work", "licensed_content"):
        ok_c, _, _ = validate_rights_basis_fields(
            basis_type=contract_type,
            agreement_ref="INTERNAL-TEMPLATE-2026",
        )
        assert ok_c is False


def test_no_bulk_auto_approval_and_commercial_ready_false(client: TestClient):
    meta = client.get("/api/meta/version")
    assert meta.status_code == 200
    body = meta.json()
    assert body["commercial_ready"] is False
    assert body["tasks_commercial_verified"] == 0
    assert body["tasks_unverified_live"] == 0

    with SessionLocal() as db:
        tasks = db.query(Task).all()
        assert len(tasks) > 0
        for t in tasks:
            assert t.rights_status == "unknown"
            assert t.commercial_publish_allowed is False
            assert t.external_ai_allowed is False


def test_family_batch_review_and_five_check_gate(client: TestClient):
    admin_tok = _login_demo(client, "admin")

    # Simulate an existing installation with archived generator submissions.
    from app.generators import generate_task
    from app.content_governance import register_task_governance
    with SessionLocal() as db:
        legacy = Task(**generate_task("math-1", 1, seed=123))
        db.add(legacy)
        db.flush()
        register_task_governance(db, legacy)
        db.commit()

    # 1. List all 52 generator families
    r_list = client.get("/api/admin/families", headers=_auth(admin_tok))
    assert r_list.status_code == 200, r_list.text
    list_body = r_list.json()
    assert list_body["total_families"] == 52
    assert len(list_body["families"]) == 52

    # 2. Inspect math-1 (10 deterministic samples, source template, overlaps)
    r_det = client.get("/api/admin/families/math-1", headers=_auth(admin_tok))
    assert r_det.status_code == 200, r_det.text
    det = r_det.json()
    assert det["topic_id"] == "math-1"
    assert det["generator_function"] == "_gen_math1"
    assert "def _gen_math1" in det["source_template"]
    assert len(det["sample_generations"]) == 10
    assert len(det["approval_checklist_required"]) == 5

    # 3. Reject approval if any checklist item is unchecked (pass explicit scoped content_version_ids — Phase 3.3 forbids blanket topic approval!)
    scoped_vids = [
        vid
        for sub in det.get("subfamilies_in_db", [])
        for vid in (sub.get("content_version_ids") or [])
    ]
    assert scoped_vids
    payload = {
        "content_version_ids": scoped_vids,
        "basis_type": "self_created",
        "holder": "Тестовый Правообладатель",
        "owner_declaration_ref": "DECL-TEST-001",
        "creation_date": "2026-12-27",
        "source_commit": "937476e",
        "evidence_ref": "git:937476e",
        "human_contribution": "Проверка в автотесте",
        "third_party_components": ["python-stdlib (PSF)"],
        "review_date": "2026-12-27",
        "reviewer_id": "test-reviewer",
        "territory": "RU",
        "term_type": "perpetual",
        "allowed_channels": ["free_practice", "paid_practice", "assessment"],
        "commercial_publish_allowed": True,
        "external_ai_allowed": False,
        "checked_template": True,
        "checked_samples": True,
        "checked_overlaps": True,
        "checked_third_party": True,
        "checked_legal_basis": False,
    }
    r_fail = client.post("/api/admin/families/math-1/approve", json=payload, headers=_auth(admin_tok))
    assert r_fail.status_code == 400

    # 4. Approve ONLY math-1 with all 5 checks true; verify math-2 stays unknown & subject_review stays draft
    payload["checked_legal_basis"] = True
    r_ok = client.post("/api/admin/families/math-1/approve", json=payload, headers=_auth(admin_tok))
    assert r_ok.status_code == 200, r_ok.text
    assert r_ok.json()["basis_type"] == "self_created"
    assert r_ok.json()["updated_tasks_count"] > 0

    with SessionLocal() as db:
        m1_tasks = db.query(Task).filter(Task.topic_id == "math-1").all()
        originals = [t for t in m1_tasks if t.origin == "internal_template"]
        drafts = [t for t in m1_tasks if t.origin == "ai_draft"]
        assert originals and len(drafts) == 12 + 18
        assert len(originals) + len(drafts) == len(m1_tasks)
        assert all(t.rights_status == "approved" for t in originals)
        assert all(t.rights_status == "unknown" and not t.commercial_publish_allowed for t in drafts)
        assert r_ok.json()["updated_tasks_count"] == len(originals)
        assert all(t.subject_review_status == "draft" for t in m1_tasks)  # strictly separated!
        m2_tasks = db.query(Task).filter(Task.topic_id == "math-2").all()
        assert all(t.rights_status == "unknown" for t in m2_tasks)
        ev = db.query(AuditEvent).filter(AuditEvent.object_type == "generator_family", AuditEvent.object_id == "math-1").first()
        assert ev is not None
        rb = db.get(RightsBasis, r_ok.json()["rights_basis_id"])
        assert rb is not None
        assert rb.owner_declaration_ref == "DECL-TEST-001"
        assert rb.agreement_ref is None


def test_speechkit_terms_separated_from_source_text_rights(client: TestClient):
    assert SPEECHKIT_PROVIDER_TERMS["standard_voices_commercial_allowed"] is True
    assert SPEECHKIT_PROVIDER_TERMS["grants_source_text_rights"] is False
    assert "5.1" in str(SPEECHKIT_PROVIDER_TERMS["clause_reference"])
    urls = SPEECHKIT_PROVIDER_TERMS["terms_urls"]
    assert "https://yandex.ru/legal/cloud_terms_speechkit/" in urls
    assert "https://yandex.ru/legal/cloud_oferta/" in urls

    student_tok = _login_demo(client, "student")
    with patch.object(settings, "PUBLICATION_MODE", "commercial"):
        r = client.post(
            "/api/tts",
            json={"text": "Тестовый текст лекции", "mascot": "pifagor", "lecture_segment_id": "unregistered-seg-999"},
            headers=_auth(student_tok),
        )
        assert r.status_code == 403, r.text
        assert "SpeechKit" in r.json()["detail"]


def test_yandex_logging_disabled_header_on_primary_fallback_and_ocr():
    ya_url = "https://llm.api.cloud.yandex.net/v1"
    headers = build_llm_headers(ya_url, "test-key")
    assert headers["x-data-logging-enabled"] == "false"

    # Non-Yandex provider should not fail or inject Yandex header erroneously
    other_headers = build_llm_headers("https://api.deepseek.com/v1", "test-key")
    assert "x-data-logging-enabled" not in other_headers

    captured_headers: list[dict[str, str]] = []

    def fake_post(url, headers=None, json=None):
        captured_headers.append(dict(headers or {}))
        resp = MagicMock()
        resp.status_code = 200
        resp.raise_for_status = MagicMock()
        if "ocr.api.cloud.yandex.net" in url:
            resp.json.return_value = {"result": {"textAnnotation": {"fullText": "x^2 = 4, ответ 2"}}}
        else:
            resp.json.return_value = {"choices": [{"message": {"content": "ОЦЕНКА: 2/2\nХорошо"}}]}
        return resp

    fake_client = MagicMock()
    fake_client.__enter__.return_value.post.side_effect = fake_post

    # Test primary YandexGPT AND fallback YandexGPT
    with (
        patch("app.llm_gateway.httpx.Client", return_value=fake_client),
        patch.object(settings, "LLM_BASE_URL", ya_url),
        patch.object(settings, "LLM_API_KEY", "ya-primary"),
        patch.object(settings, "LLM_MODEL", "yandexgpt-lite"),
        patch.object(settings, "LLM_FALLBACK_BASE_URL", ya_url),
        patch.object(settings, "LLM_FALLBACK_API_KEY", "ya-fallback"),
        patch.object(settings, "LLM_FALLBACK_MODEL", "yandexgpt"),
    ):
        res_primary = ask_mascot("math", "Как решить квадратное уравнение?", external_ai_allowed=True)
        assert "ОЦЕНКА" in res_primary["reply"]
        res_fallback = ask_mascot("math", "Как решить квадратное уравнение?", lite_mode=True, external_ai_allowed=True)
        assert "ОЦЕНКА" in res_fallback["reply"]

    assert len(captured_headers) >= 2
    assert all(h.get("x-data-logging-enabled") == "false" for h in captured_headers)

    # Test Vision OCR header
    ocr_headers: list[dict[str, str]] = []

    def fake_ocr_post(url, headers=None, json=None):
        ocr_headers.append(dict(headers or {}))
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {"result": {"textAnnotation": {"fullText": "2 + 2 = 4"}}}
        return resp

    fake_ocr_client = MagicMock()
    fake_ocr_client.__enter__.return_value.post.side_effect = fake_ocr_post

    tiny_b64 = base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 32).decode("ascii")
    with (
        patch("app.llm_gateway.httpx.Client", return_value=fake_ocr_client),
        patch.object(settings, "YANDEX_TTS_API_KEY", "ocr-key"),
        patch.object(settings, "YANDEX_FOLDER_ID", "folder-test"),
    ):
        text, provider = extract_text_from_image_b64(f"data:image/jpeg;base64,{tiny_b64}")
        assert text == "2 + 2 = 4"
        assert provider.startswith("yandex-ocr:")
    assert ocr_headers and ocr_headers[0].get("x-data-logging-enabled") == "false"


def test_deepseek_pii_and_photo_firewall():
    raw_pii = "Иванов Петр Сергеевич, email ivan@example.ru, тел +7 999 111-22-33, код BS-ABC123, паспорт 4510 123456"
    markers = detect_personal_data_markers(raw_pii, extra_names=["Петр"])
    assert "fio" in markers
    assert "email" in markers
    assert "phone" in markers
    assert "account_code" in markers
    assert "passport" in markers
    cleaned = anonymize_text(raw_pii, extra_names=["Петр"])
    assert "ivan@example.ru" not in cleaned
    assert "BS-ABC123" not in cleaned
    assert "4510 123456" not in cleaned

    called_urls: list[str] = []

    def fake_post(url, headers=None, json=None):
        called_urls.append(url)
        resp = MagicMock()
        resp.status_code = 200
        resp.raise_for_status = MagicMock()
        resp.json.return_value = {"choices": [{"message": {"content": "ОЦЕНКА: 1/2\nРФ-контур"}}]}
        return resp

    fake_client = MagicMock()
    fake_client.__enter__.return_value.post.side_effect = fake_post

    with (
        patch("app.llm_gateway.httpx.Client", return_value=fake_client),
        patch.object(settings, "LLM_BASE_URL", "https://api.deepseek.com/v1"),
        patch.object(settings, "LLM_API_KEY", "ds-key"),
        patch.object(settings, "LLM_MODEL", "deepseek-chat"),
        patch.object(settings, "LLM_FALLBACK_BASE_URL", "https://llm.api.cloud.yandex.net/v1"),
        patch.object(settings, "LLM_FALLBACK_API_KEY", "ya-key"),
        patch.object(settings, "LLM_FALLBACK_MODEL", "yandexgpt-lite"),
    ):
        # 1. Message with FIO + contact must NEVER hit api.deepseek.com
        ask_mascot("math", "Меня зовут Сидоров Алексей, помоги с x^2 = 9, +79991234567", user_name="Алексей")
        # 2. Part 2 with photo MUST NEVER hit api.deepseek.com
        res_p2 = check_part2_solution(
            "math",
            "13",
            "Решите уравнение",
            "Моё решение x = 3 и x = -3",
            has_image_or_document=True,
        )
        assert res_p2["verification_status"] == "model_feedback"

    assert called_urls
    assert all("deepseek.com" not in u for u in called_urls), called_urls
    assert all("cloud.yandex.net" in u for u in called_urls), called_urls


def test_registration_age_categories_and_under14_parent_payer(client: TestClient):
    suf = secrets.token_hex(4)
    # 1. offer_accepted=False rejected
    r_no_offer = client.post(
        "/api/auth/register",
        json={
            "name": "Тест",
            "email": f"nooffer-{suf}@example.ru",
            "password": "Password123!",
            "consent_pdn": True,
            "offer_accepted": False,
        },
    )
    assert r_no_offer.status_code == 400

    # 2. Student registers without parent consent; marketing consent stays separate (False)
    r_u14 = client.post(
        "/api/auth/register",
        json={
            "name": "Ученик 12",
            "email": f"u14ok-{suf}@example.ru",
            "password": "Password123!",
            "role": "student",
            "age_category": "under_14",
            "consent_pdn": True,
            "consent_parent": False,
            "offer_accepted": True,
            "consent_marketing": False,
        },
    )
    assert r_u14.status_code == 200, r_u14.text
    u14_data = r_u14.json()
    assert u14_data["user"]["offer_accepted"] is True
    assert u14_data["user"]["consent_marketing"] is False
    assert u14_data["user"]["parent_consent_status"] == "not_required"

    # 3. Student can create an order without parent consent
    r_order = client.post(
        "/api/orders",
        json={"tariff_code": "math_1m", "payment_method": "sbp"},
        headers=_auth(u14_data["token"]),
    )
    assert r_order.status_code == 200, r_order.text


def test_frozen_tariff_snapshot_and_no_20pct_refund_cap(client: TestClient):
    suf = secrets.token_hex(4)
    r_adult = client.post(
        "/api/auth/register",
        json={
            "name": "Совершеннолетний Ученик",
            "email": f"adult-{suf}@example.ru",
            "password": "Password123!",
            "role": "student",
            "age_category": "adult_18_plus",
            "consent_pdn": True,
            "offer_accepted": True,
            "consent_marketing": True,
        },
    )
    assert r_adult.status_code == 200, r_adult.text
    tok = r_adult.json()["token"]

    r_ord = client.post(
        "/api/orders",
        json={"tariff_code": "math_1m", "payment_method": "sbp"},
        headers=_auth(tok),
    )
    assert r_ord.status_code == 200, r_ord.text
    ord_data = r_ord.json()["order"]
    assert ord_data["tariff_version"] == "2026-03"
    assert ord_data["terms_version"] == settings.LEGAL_DOCS_VERSION
    assert ord_data["terms_snapshot"]["refund_policy"] == "russian_law_no_20pct_cap"

    r_pay = client.post(f"/api/orders/{ord_data['id']}/confirm-demo", headers=_auth(tok))
    assert r_pay.status_code == 200, r_pay.text

    # Simulate 100% usage of quotas — refund request must STILL succeed (no 20% cap!)
    with SessionLocal() as db:
        o = db.get(Order, ord_data["id"])
        assert o and o.subscription_id
        sub = db.get(Subscription, o.subscription_id)
        assert sub
        assert sub.tariff_version == "2026-03"
        assert sub.terms_version == settings.LEGAL_DOCS_VERSION
        sub.messages_used = sub.messages_limit
        sub.part2_used = sub.part2_limit
        sub.voice_minutes_used = sub.voice_minutes_limit
        db.commit()

    r_ref = client.post(
        f"/api/orders/{ord_data['id']}/refund-request",
        json={"reason": "Отказ от договора по ст. 32 ЗоЗПП РФ"},
        headers=_auth(tok),
    )
    assert r_ref.status_code == 200, r_ref.text
    assert r_ref.json()["refund_status"] == "requested"

    # Repo-level static checks (executed in full-repo CI/local; backend-only Docker image omits site/ and docs/)
    landing_path = REPO_ROOT / "site" / "landing.js"
    if landing_path.is_file():
        landing_txt = landing_path.read_text(encoding="utf-8")
        assert "менее 20%" not in landing_txt.lower()

    docs_dir = REPO_ROOT / "docs"
    if docs_dir.is_dir():
        for fname in (
            "LEGAL_CONTENT_REGISTER.md",
            "LEGAL_PROVIDER_REGISTER.md",
            "LEGAL_DATA_FLOW.md",
            "LEGAL_OWNER_DECLARATION_DRAFT.md",
            "LEGAL_THIRD_PARTY_LICENSES.md",
            "LEGAL_RELEASE_CHECKLIST.md",
        ):
            assert (docs_dir / fname).is_file(), f"Missing docs/{fname}"


def test_practice_only_ungraded_quiz_mode(client: TestClient):
    student_tok = _login_demo(client, "student")
    r = client.get("/api/topics/math-1/test?practice_only=true", headers=_auth(student_tok))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["practice_only"] is True
    assert body["scope"] == "practice_test"
    assert body["is_graded"] is False
    assert body["assessment_id"] is not None


def test_commercial_lecture_exact_release_and_audio(client, monkeypatch):
    from app.lectures import LECTURES
    from app.models import (ContentItem, ContentVersion, ContentRelease, ContentReview,
                            ContentPermission, RightsBasis, utcnow)

    admin = _auth(_login_demo(client, "admin"))
    assert "MTASKS" in client.get("/api/landing/widgets").text
    assert client.get("/api/landing/demos").status_code == 200
    monkeypatch.setattr(settings, "PUBLICATION_MODE", "commercial")
    assert not client.get("/api/landing/widgets").content
    assert client.get("/api/landing/demos").status_code == 403
    for tid in LECTURES:
        response = client.get(f"/api/topics/{tid}", headers=admin)
        assert response.status_code == 200
        data = response.json()
        assert not data["practice_tasks"]
        assert "intro" not in data["lecture"] and "quick" not in data["lecture"]
        assert all(s["withdrawn"] and not s["speech"] and "check" not in s
                   for s in data["lecture"]["segments"])

    seg = LECTURES["math-1"]["segments"][0]
    with SessionLocal() as db:
        item = ContentItem(kind="lecture_seg", topic_id="math-1", origin="staff",
                           ref_key="lecture_seg:" + seg["id"])
        basis = RightsBasis(type="staff", holder="Test", agreement_ref="TEST-ONLY",
                            territory="RU", term_type="perpetual", status="approved")
        db.add_all([item, basis])
        db.flush()
        ver = ContentVersion(item_id=item.id, revision=1, payload=seg, raw_hash="r", norm_hash="n")
        db.add(ver)
        db.flush()
        db.add(ContentReview(version_id=ver.id, subject_status="reviewed", legal_status="approved",
                             editorial_status="reviewed", audio_status="reviewed"))
        for channel in ("free_practice", "audio"):
            db.add(ContentPermission(version_id=ver.id, basis_id=basis.id, channel=channel,
                                     allowed=True, commercial=True))
            db.add(ContentRelease(version_id=ver.id, channel=channel, status="live", activated_at=utcnow()))
        db.commit()
        path = "/api/topics/math-1"
        assert client.get(path).json()["lecture"]["segments"][0]["speech"] == seg["speech"]
        body = {"mascot": "pifagor", "lecture_segment_id": seg["id"], "text": "Подмена"}
        with patch("app.routers.tutor.synthesize_speech_with_timings",
                   return_value=(b"audio", "audio/mpeg", False, "test", None)) as synth:
            assert client.post("/api/tts", headers=admin, json=body).status_code == 403
            synth.assert_not_called()
            body["text"] = " ".join(seg["speech"].split())
            assert client.post("/api/tts", headers=admin, json=body).status_code == 200
        ver.payload = {**seg, "speech": "Другая редакция"}
        db.commit()
        assert client.get(path).json()["lecture"]["segments"][0]["withdrawn"]
        ver.payload = seg
        db.add(ContentRelease(version_id=ver.id, channel="free_practice", status="withdrawn"))
        db.commit()
        assert client.get(path).json()["lecture"]["segments"][0]["withdrawn"]
