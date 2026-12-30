from __future__ import annotations

import os
from pathlib import Path

TEST_DB_PATH = Path("./test_ege.db")
os.environ["DATABASE_URL"] = "sqlite:///./test_ege.db"
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-32bytes-minimum-safe"
os.environ["ENABLE_DEMO_LOGIN"] = "true"
os.environ["LLM_BASE_URL"] = ""
os.environ["LLM_API_KEY"] = ""
os.environ["LLM_MODEL"] = ""
os.environ["LLM_FALLBACK_BASE_URL"] = ""
os.environ["LLM_FALLBACK_API_KEY"] = ""
os.environ["LLM_FALLBACK_MODEL"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.generators import generate_batch_for_topic  # noqa: E402
from app.lectures import get_lecture  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Task  # noqa: E402
from app.security import anonymize_text  # noqa: E402
from app.seed import TOPICS_SEED  # noqa: E402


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


def test_health_and_anonymize(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "bez-shpor-api"
    assert body["db"] == "ok"
    assert body.get("version")

    cleaned = anonymize_text("Пиши на test.user@mail.ru или +7 (999) 123-45-67, tg @student_ivan")
    assert "test.user@mail.ru" not in cleaned
    assert "123-45-67" not in cleaned
    assert "@student_ivan" not in cleaned


def test_leads_events_and_site_assistant(client: TestClient):
    r_lead = client.post(
        "/api/leads",
        json={"kind": "lead", "name": "Ольга", "email": "olga@example.ru", "message": "Хочу пробный урок"},
    )
    assert r_lead.status_code == 200
    assert r_lead.json()["status"] == "ok"
    assert r_lead.json()["ticket_number"].startswith("BS-")

    r_ev = client.post("/api/events", json={"event": "cta_click", "path": "/", "meta": {"btn": "trial"}})
    assert r_ev.status_code == 200
    assert r_ev.json() == {"ok": True}

    r_asst = client.post("/api/site-assistant", json={"message": "Сколько стоит обучение?"})
    assert r_asst.status_code == 200
    assert "890" in r_asst.json()["reply"]
    assert "suggestions" in r_asst.json()

    r_op = client.post(
        "/api/site-assistant",
        json={"message": "Позовите оператора, пожалуйста", "email": "help@example.ru"},
    )
    assert r_op.status_code == 200
    assert r_op.json().get("ticket_number", "").startswith("BS-")


def test_register_requires_consent_and_referral_flow(client: TestClient):
    bad = client.post(
        "/api/auth/register",
        json={
            "name": "Без Согласия",
            "email": "no-consent@example.ru",
            "password": "password1",
            "consent_pdn": False,
        },
    )
    assert bad.status_code == 400

    # Register referrer
    r1 = client.post(
        "/api/auth/register",
        json={
            "name": "Иван Реферер",
            "email": "ref1@example.ru",
            "password": "password1",
            "consent_pdn": True,
        },
    )
    assert r1.status_code == 200
    t1 = r1.json()["token"]
    ref_code = r1.json()["user"]["referral_code"]
    assert r1.json()["user"]["bonus_points"] == 15

    # Register invited friend
    r2 = client.post(
        "/api/auth/register",
        json={
            "name": "Мария Друг",
            "email": "friend1@example.ru",
            "password": "password1",
            "consent_pdn": True,
            "referral_code": ref_code,
        },
    )
    assert r2.status_code == 200
    t2 = r2.json()["token"]
    assert r2.json()["user"]["bonus_points"] == 15

    # Anti-self-referral check on order promo
    self_promo = client.post(
        "/api/orders",
        headers=_auth(t2),
        json={"tariff_code": "math_1m", "promo_code": r2.json()["user"]["referral_code"], "payment_method": "sbp"},
    )
    assert self_promo.status_code == 400

    # Friend buys math_1m using max bonus points (>15% requested, capped at 15% = 133)
    order_r = client.post(
        "/api/orders",
        headers=_auth(t2),
        json={"tariff_code": "math_1m", "use_bonus_points": 500, "payment_method": "sbp"},
    )
    assert order_r.status_code == 200
    order = order_r.json()["order"]
    assert order["bonus_used"] == 15  # only has 15 points, capped <= 133
    assert order["final_price_rub"] == 875

    confirm_r = client.post(f"/api/orders/{order['id']}/confirm-demo", headers=_auth(t2))
    assert confirm_r.status_code == 200
    assert confirm_r.json()["order"]["status"] == "paid"
    assert confirm_r.json()["receipt_demo"]["fiscal_mode"] == "NPD-422FZ-DEMO"

    # Friend: 15 - 15 + 15 (sbp) + 80 (referral) = 95
    me2 = client.get("/api/auth/me", headers=_auth(t2)).json()
    assert me2["user"]["bonus_points"] == 95
    assert me2["subscription"]["tariff_code"] == "math_1m"

    # Referrer: 15 + 80 = 95
    gam1 = client.get("/api/gamification", headers=_auth(t1)).json()
    assert gam1["bonus_points"] == 95
    assert gam1["referral"]["paid_count"] == 1
    assert gam1["referral"]["earned_points"] == 80

    # Cancel renew
    cancel_r = client.post(f"/api/orders/{order['id']}/cancel-renew", headers=_auth(t2))
    assert cancel_r.status_code == 200
    assert cancel_r.json()["order"]["auto_renew"] is False


def test_student_learning_flow(client: TestClient):
    login = client.post("/api/auth/demo-login", json={"role": "student"})
    assert login.status_code == 200
    token = login.json()["token"]
    headers = _auth(token)

    # Dashboard & topics
    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    assert "predicted_scores" in dash.json()["stats"]

    topics = client.get("/api/topics", headers=headers).json()
    assert len(topics) == 52

    detail = client.get("/api/topics/math-2", headers=headers).json()
    assert len(detail["lecture"]["segments"]) >= 12
    assert detail["task_counts"] == {"1": 12, "2": 0, "3": 0}

    # Lecture complete awards +5 once
    lc1 = client.post("/api/topics/math-2/lecture-complete", headers=headers).json()
    assert lc1["bonus_awarded"] == 5
    lc2 = client.post("/api/topics/math-2/lecture-complete", headers=headers).json()
    assert lc2["bonus_awarded"] == 0

    # Tasks endpoint hides answers
    tasks = client.get("/api/tasks?topic_id=math-1", headers=headers).json()
    assert len(tasks) >= 12
    for t in tasks:
        assert "answer" not in t
        assert "solution_md" not in t

    # Hint endpoint
    task_id = tasks[0]["id"]
    h = client.post(f"/api/tasks/{task_id}/hint", json={"step": 1}).json()
    assert h["step"] == 1
    assert h["total_hints"] == 1

    # Test endpoint returns exactly 9 tasks in 4/3/2 difficulty split
    test_data = client.get("/api/topics/inf-1/test").json()
    assert len(test_data["tasks"]) == 9
    assert [t["difficulty"] for t in test_data["tasks"]] == [1, 1, 1, 1, 2, 2, 2, 3, 3]

    # Submit wrong answers without assessment_id -> ungraded practice (never passed)
    sub_fail = client.post(
        "/api/topics/inf-1/test/submit",
        headers=headers,
        json={"answers": [{"task_id": t["id"], "answer": "999999"} for t in test_data["tasks"]]},
    ).json()
    assert sub_fail["passed"] is False
    assert sub_fail["total"] == 9
    assert sub_fail["next_review_days"] is None


def test_tutor_cheatsheet_filter_and_faq_cache(client: TestClient):
    token = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    headers = _auth(token)

    # Cheatsheet blocked
    ch = client.post(
        "/api/tutor/chat",
        headers=headers,
        json={"subject": "math", "message": "Дай шпаргалку и просто ответ чтобы списать"},
    ).json()
    assert ch["blocked_cheatsheet"] is True
    assert ch["mascot"] == "pifagor"

    # Segment FAQ cache hit
    faq = client.post(
        "/api/tutor/chat",
        headers=headers,
        json={
            "subject": "math",
            "topic_id": "math-1",
            "lecture_segment_id": "math-1-s1",
            "message": "Почему (-7)² это +49, а не -49?",
        },
    ).json()
    assert faq["cache_hit"] is True
    assert "49" in faq["reply"]

    hist = client.get("/api/tutor/history?subject=math", headers=headers).json()
    assert len(hist["messages"]) >= 4


def test_parent_privacy_and_admin_endpoints(client: TestClient):
    parent_token = client.post("/api/auth/demo-login", json={"role": "parent"}).json()["token"]
    children = client.get("/api/parent/children", headers=_auth(parent_token)).json()["children"]
    assert len(children) >= 1
    assert "weekly_report" in children[0]
    assert "messages" not in children[0]
    assert "tutor_messages" not in children[0]

    # Student cannot access admin
    student_token = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    forbidden = client.get("/api/admin/overview", headers=_auth(student_token))
    assert forbidden.status_code == 403

    # Admin can access overview, tasks, generate, patch, leads
    admin_token = client.post("/api/auth/demo-login", json={"role": "admin"}).json()["token"]
    adm_h = _auth(admin_token)

    ov = client.get("/api/admin/overview", headers=adm_h)
    assert ov.status_code == 200
    assert ov.json()["tasks_total"] >= 624

    gen = client.post("/api/admin/tasks/generate", headers=adm_h, json={"subject": "math", "count_per_topic": 3})
    assert gen.status_code == 200
    assert gen.json()["created_count"] >= 78

    created_id = gen.json()["tasks"][0]["id"]
    patched = client.patch(
        f"/api/admin/tasks/{created_id}",
        headers=adm_h,
        json={"is_active": False, "source": "methodist"},
    )
    assert patched.status_code == 200
    assert patched.json()["task"]["is_active"] is False
    assert patched.json()["task"]["source"] == "staff"

    leads = client.get("/api/admin/leads", headers=adm_h)
    assert leads.status_code == 200
    assert len(leads.json()) >= 1


def test_part2_fipi_checker(client: TestClient):
    token = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    headers = _auth(token)

    # Too short attempt rejected politely (anti-cheatsheet policy)
    short_res = client.post(
        "/api/tutor/check-part2",
        headers=headers,
        json={"subject": "math", "kim_number": "13", "statement": "sin x = 1/2", "solution": "дай ответ"},
    )
    assert short_res.status_code == 200
    assert short_res.json()["blocked_cheatsheet"] is True

    # Real attempt returns honest unavailable state when external LLM is not configured (R03)
    ok_res = client.post(
        "/api/tutor/check-part2",
        headers=headers,
        json={
            "subject": "math",
            "kim_number": "13",
            "statement": "Решите уравнение cos(x) = 1/2 на [0; 2π]",
            "solution": "ОДЗ: любое x.\nx = ±π/3 + 2πk, k ∈ Z.\nНа отрезке [0; 2π] подходят π/3 и 5π/3.\nОтвет: π/3; 5π/3.",
            "max_points": 2,
        },
    )
    assert ok_res.status_code == 200
    body = ok_res.json()
    assert body["verification_status"] == "unavailable"
    assert body["score"] is None
    assert body["max_points"] == 2
    assert body["criteria_md"]
    assert body["blocked_cheatsheet"] is False

    # Deliberately wrong solution must NOT receive 2/2 or deduct quota when LLM is unavailable (R03)
    wrong_res = client.post(
        "/api/tutor/check-part2",
        headers=headers,
        json={
            "subject": "math",
            "kim_number": "13",
            "statement": "Решите уравнение x + 1 = 3",
            "solution": "ОДЗ: x — любое число.\nx = 9.\nОтвет: 9.",
            "max_points": 2,
        },
    )
    assert wrong_res.status_code == 200
    wbody = wrong_res.json()
    assert wbody["verification_status"] == "unavailable"
    assert wbody["score"] is None
    assert wbody["blocked_cheatsheet"] is False


def test_all_52_topics_generators_and_lectures():
    assert len(TOPICS_SEED) == 52
    tracks = {(t["subject"], t["exam_type"]) for t in TOPICS_SEED}
    assert tracks == {("math", "ege"), ("inf", "ege"), ("math", "oge"), ("inf", "oge")}
    for track in tracks:
        assert any(t["is_free_trial"] for t in TOPICS_SEED if (t["subject"], t["exam_type"]) == track)

    for idx, t in enumerate(TOPICS_SEED, start=1):
        tid = t["id"]
        batch = generate_batch_for_topic(tid, counts={1: 5, 2: 4, 3: 3}, seed_prefix=500 + idx)
        assert len(batch) == 12, f"{tid}: got {len(batch)}"
        assert len({item["statement_md"] for item in batch}) == 12, f"{tid}: duplicate statements"
        for item in batch:
            assert item["topic_id"] == tid
            assert item["subject"] == t["subject"]
            assert item["exam_type"] == t["exam_type"]
            assert len(item["hints"]) == 3, f"{tid}: expected 3 hints"
            assert item["answer"] != ""
            assert item["source"] == "internal_template"
            assert item["license"] == "unverified"
            assert item["is_active"] is True

        lec = get_lecture(tid)
        assert lec is not None, f"Missing lecture for {tid}"
        segs = lec["segments"]
        assert 6 <= len(segs) <= 30, f"{tid}: expected full adaptive lecture >= 6 segments, got {len(segs)}"
        if tid == "math-1":
            assert len(segs) >= 12, f"math-1 expected full lecture >= 12 segments, got {len(segs)}"
        if tid in ("math-1", "inf-1", "oge-math-1", "oge-inf-1"):
            assert len(segs) >= 6, f"{tid} intro lecture expected >= 6 segments, got {len(segs)}"
        if tid in ("math-3", "math-7", "inf-5", "inf-7"):
            assert len(segs) >= 10, f"{tid} deep lecture expected >= 10 segments, got {len(segs)}"
        if tid in ("math-4", "math-5", "math-6", "inf-2", "inf-3", "inf-4"):
            assert len(segs) >= 8, f"{tid} batch2 lecture expected >= 8 segments, got {len(segs)}"
        if tid in ("math-8", "math-9", "inf-6", "inf-8", "inf-9", "inf-10"):
            assert len(segs) >= 6, f"{tid} batch3 lecture expected >= 6 segments, got {len(segs)}"
        if tid in ("math-10", "math-11", "math-12", "math-13", "math-14", "inf-11", "inf-12", "inf-13", "inf-14"):
            assert len(segs) >= 6, f"{tid} batch4 lecture expected >= 6 segments, got {len(segs)}"
        for seg in segs:
            for field in ("id", "title", "speech", "formula_or_code", "kind", "widget", "alt_simpler", "alt_example", "faq", "check"):
                assert field in seg, f"{tid}/{seg.get('id')} missing {field}"


def test_mock_exam_lifecycle_ege_and_oge(client: TestClient):
    # Register a clean student for exact bonus & achievement assertions
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Пробник Тест",
            "email": "mocktest@example.ru",
            "password": "password1",
            "consent_pdn": True,
        },
    )
    assert reg.status_code == 200
    headers = _auth(reg.json()["token"])
    start_bonus = reg.json()["user"]["bonus_points"]

    # 1. Start EGE Math mock exam
    s_math = client.post("/api/exams/start", headers=headers, json={"subject": "math", "exam_type": "ege"})
    assert s_math.status_code == 200
    m_data = s_math.json()
    assert m_data["time_limit_sec"] == 1800
    assert len(m_data["tasks"]) == 10
    assert [t["difficulty"] for t in m_data["tasks"]] == [1, 1, 1, 1, 2, 2, 2, 2, 3, 3]
    for t in m_data["tasks"]:
        assert "answer" not in t
        assert "solution_md" not in t

    # Another user cannot submit someone else's exam
    other_token = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    forbid = client.post(
        f"/api/exams/{m_data['exam_id']}/submit",
        headers=_auth(other_token),
        json={"answers": []},
    )
    assert forbid.status_code == 404  # Do not disclose another account's exam.

    # Look up real answers from DB to submit 6 correct, 4 wrong
    with SessionLocal() as db:
        ans_by_id = {t["id"]: db.get(Task, t["id"]).answer for t in m_data["tasks"]}

    answers_payload = [
        {"task_id": t["id"], "answer": ans_by_id[t["id"]] if i < 6 else "WRONG_ANS"}
        for i, t in enumerate(m_data["tasks"])
    ]
    sub_math = client.post(
        f"/api/exams/{m_data['exam_id']}/submit",
        headers=headers,
        json={"answers": answers_payload, "elapsed_sec": 740},
    )
    assert sub_math.status_code == 200
    mr = sub_math.json()
    assert mr["correct_count"] == 6
    assert mr["primary_score"] == 6
    assert mr["total"] == 10
    assert mr["scaled_score"] == 60
    assert mr["grade_oge"] is None
    assert mr["bonus_awarded"] == 15
    assert 0 <= mr["elapsed_sec"] < 740  # Browser elapsed_sec cannot override the server clock.
    assert len(mr["weak_topics"]) >= 1
    assert len(mr["items"]) == 10
    assert all("solution_md" in it and "expected_answer" in it for it in mr["items"])

    # Protection against duplicate submit on same exam_id
    sub_dup = client.post(
        f"/api/exams/{m_data['exam_id']}/submit",
        headers=headers,
        json={"answers": answers_payload, "elapsed_sec": 100},
    )
    assert sub_dup.status_code == 200
    assert sub_dup.json()["bonus_awarded"] == 0
    assert sub_dup.json()["items"] == mr["items"]

    # A historical exam retains its score, but not access to archived questions.
    from app.models import MockExam
    with SessionLocal() as db:
        exam = db.get(MockExam, m_data["exam_id"])
        exam.details = [{**item, "task_id": -1} for item in exam.details]
        db.commit()
    replay = client.post(
        f"/api/exams/{m_data['exam_id']}/submit", headers=headers,
        json={"answers": answers_payload, "elapsed_sec": 100},
    )
    assert replay.status_code == 200
    assert replay.json()["items"] == []
    assert replay.json()["correct_count"] == 6

    gam = client.get("/api/gamification", headers=headers).json()
    assert gam["bonus_points"] == start_bonus + 15
    ach_map = {a["code"]: a["unlocked"] for a in gam["achievements"]}
    assert ach_map.get("first_mock_exam") is True

    # 2. Start & submit OGE Inf mock exam (8 correct -> grade 5, scaled 80%)
    s_inf = client.post("/api/exams/start", headers=headers, json={"subject": "inf", "exam_type": "oge"})
    assert s_inf.status_code == 200
    i_data = s_inf.json()
    assert len(i_data["tasks"]) == 10
    for t in i_data["tasks"]:
        assert "answer" not in t
        assert "solution_md" not in t

    with SessionLocal() as db:
        inf_ans = {t["id"]: db.get(Task, t["id"]).answer for t in i_data["tasks"]}

    inf_payload = [
        {"task_id": t["id"], "answer": inf_ans[t["id"]] if idx < 8 else "WRONG"}
        for idx, t in enumerate(i_data["tasks"])
    ]
    sub_inf = client.post(
        f"/api/exams/{i_data['exam_id']}/submit",
        headers=headers,
        json={"answers": inf_payload},
    )
    assert sub_inf.status_code == 200
    ir = sub_inf.json()
    assert ir["correct_count"] == 8
    assert ir["scaled_score"] == 80
    assert ir["grade_oge"] is None

    from app.routers.exams import _score_mock_exam
    assert _score_mock_exam("math", "oge", 8, 18) == (44, None)

    # History returns both finished exams, newest first
    hist = client.get("/api/exams/history", headers=headers)
    assert hist.status_code == 200
    h_list = hist.json()
    assert len(h_list) == 2
    assert h_list[0]["exam_id"] == i_data["exam_id"]
    assert h_list[1]["exam_id"] == m_data["exam_id"]

    # Dashboard includes mock_exams_count
    dash = client.get("/api/dashboard", headers=headers).json()
    assert dash["stats"]["mock_exams_count"] == 2


def test_python_code_sandbox(client: TestClient):
    # Unauthorized request must be rejected
    unauth = client.post("/api/code/run", json={"code": "print(1)"})
    assert unauth.status_code == 401

    token = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    headers = _auth(token)

    # Real Python 3.12 features: lru_cache, itertools, loops
    ok_code = (
        "from functools import lru_cache\n"
        "import itertools\n"
        "@lru_cache(None)\n"
        "def fib(n):\n"
        "    return n if n < 2 else fib(n-1) + fib(n-2)\n"
        "print(fib(10), len(list(itertools.permutations('abc'))))\n"
    )
    r_ok = client.post("/api/code/run", headers=headers, json={"code": ok_code})
    assert r_ok.status_code == 200
    d_ok = r_ok.json()
    assert d_ok["ok"] is True, d_ok
    assert d_ok["stdout"].strip() == "55 6"
    assert d_ok["timed_out"] is False

    # Dangerous import blocked
    r_os = client.post("/api/code/run", headers=headers, json={"code": "import os\nprint(os.listdir('.'))"})
    assert r_os.status_code == 200
    d_os = r_os.json()
    assert d_os["ok"] is False
    assert "запрещ" in d_os["stderr"].lower()

    # Dunder escape blocked
    r_dunder = client.post("/api/code/run", headers=headers, json={"code": "print(().__class__.__bases__)"})
    assert r_dunder.status_code == 200
    d_dunder = r_dunder.json()
    assert d_dunder["ok"] is False
    assert "запрещ" in d_dunder["stderr"].lower()

    # Infinite loop protection
    r_loop = client.post("/api/code/run", headers=headers, json={"code": "while True:\n    pass"})
    assert r_loop.status_code == 200
    d_loop = r_loop.json()
    assert d_loop["ok"] is False
    assert d_loop["timed_out"] is True


def test_tts_endpoint_cache_and_auth(client: TestClient, monkeypatch, tmp_path):
    from app import tts_service
    from app.config import settings

    # Unauthorized rejected
    assert client.post("/api/tts", json={"text": "Привет"}).status_code == 401

    token = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    headers = _auth(token)

    # Without API key returns 503
    monkeypatch.setattr(settings, "YANDEX_TTS_API_KEY", "")
    monkeypatch.setattr(settings, "LLM_FALLBACK_API_KEY", "")
    monkeypatch.setattr(settings, "MEDIA_DIR", str(tmp_path))
    assert client.post("/api/tts", headers=headers, json={"text": "Тест без ключа"}).status_code == 503

    # With mocked SpeechKit v3 response -> MISS then HIT
    import base64
    import json

    fake_mp3 = b"ID3" + b"\x00" * 200
    fake_v3_body = json.dumps({"result": {"audioChunk": {"data": base64.b64encode(fake_mp3).decode("ascii")}}})
    calls = {"count": 0}

    class _FakeResp:
        status_code = 200
        content = b""
        text = fake_v3_body

        def raise_for_status(self):
            return None

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, headers=None, json=None):
            calls["count"] += 1
            return _FakeResp()

    monkeypatch.setattr(settings, "YANDEX_TTS_API_KEY", "test-yandex-key")
    monkeypatch.setattr(settings, "YANDEX_FOLDER_ID", "b1gtest")
    monkeypatch.setattr(tts_service.httpx, "Client", _FakeClient)

    r1 = client.post("/api/tts", headers=headers, json={"text": "Формула: x² − 1 ≠ 0", "mascot": "pifagor"})
    assert r1.status_code == 200
    assert r1.headers["content-type"].startswith("audio/mpeg")
    assert r1.headers["x-tts-cache"] == "MISS"
    assert r1.headers["x-tts-voice"] == "denis"
    assert r1.content == fake_mp3
    assert calls["count"] == 1

    r2 = client.post("/api/tts", headers=headers, json={"text": "Формула: x² − 1 ≠ 0", "mascot": "pifagor"})
    assert r2.status_code == 200
    assert r2.headers["x-tts-cache"] == "HIT"
    assert r2.content == fake_mp3
    assert calls["count"] == 1

    norm = tts_service.normalize_speech_text("Дискриминант, range() в Python и cos(x)")
    assert "дискримин+ант" in norm
    assert "рэйндж" in norm
    assert "Пит+он" in norm
    assert "к+осинус" in norm

    math_norm = tts_service.normalize_speech_text("Выпиши a, b и c, посчитай D = b² − 4ac", mascot="pifagor")
    assert "а" in math_norm
    assert "бэ" in math_norm
    assert "цэ" in math_norm
    assert "дискримин+ант" in math_norm
    import re as _re
    assert not _re.search(r"(?<![A-Za-z])[abcD](?![A-Za-z])", math_norm)

    long_text = " ".join(["Первое предложение с объяснением формулы."] * 8)
    chunks = tts_service._split_text_chunks(long_text, max_len=190)
    assert len(chunks) >= 2
    assert all(len(c) <= 190 for c in chunks)


def test_diagnostic_notifications_and_parent_analytics(client: TestClient):
    import uuid

    uniq = uuid.uuid4().hex[:6]
    s_reg = client.post(
        "/api/auth/register",
        json={
            "name": "Тест Диагностики",
            "email": f"diag_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "grade": 11,
            "exam_type": "ege",
            "consent_pdn": True,
            "consent_parent": True,
        },
    )
    assert s_reg.status_code == 200
    s_token = s_reg.json()["token"]
    s_headers = _auth(s_token)
    invite_code = s_reg.json()["user"]["invite_code"]

    p_reg = client.post(
        "/api/auth/register",
        json={
            "name": "Родитель Тест",
            "email": f"parent_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "parent",
            "consent_pdn": True,
        },
    )
    assert p_reg.status_code == 200
    p_token = p_reg.json()["token"]
    p_headers = _auth(p_token)

    lnk = client.post("/api/parent/link", headers=p_headers, json={"invite_code": invite_code})
    assert lnk.status_code == 200

    # 1. Start diagnostic (no answer leaked)
    start = client.get("/api/diagnostic/start?exam_type=ege", headers=s_headers)
    assert start.status_code == 200
    tasks = start.json()["tasks"]
    assert 2 <= len(tasks) <= 6
    assert all("answer" not in t for t in tasks)

    # 2. Submit diagnostic (intentionally wrong answers to create weak topics)
    sub1 = client.post(
        "/api/diagnostic/submit",
        headers=s_headers,
        json={
            "exam_type": "ege",
            "target_score": 85,
            "hours_per_week": 6,
            "answers": [{"task_id": t["id"], "answer": "wrong_xyz"} for t in tasks],
        },
    )
    assert sub1.status_code == 200
    body1 = sub1.json()
    assert body1["total"] == len(tasks)
    assert body1["bonus_awarded"] == 15
    assert len(body1["weak_topics"]) >= 1
    assert len(body1["priority_plan"]) >= 1

    # Retaking diagnostic should not double-award bonus
    sub2 = client.post(
        "/api/diagnostic/submit",
        headers=s_headers,
        json={
            "exam_type": "ege",
            "target_score": 85,
            "hours_per_week": 6,
            "answers": [{"task_id": t["id"], "answer": "wrong_xyz"} for t in tasks],
        },
    )
    assert sub2.status_code == 200
    assert sub2.json()["bonus_awarded"] == 0

    # Dashboard shows diagnostic and prioritizes weak topics
    dash = client.get("/api/dashboard", headers=s_headers).json()
    assert dash["diagnostic"] is not None
    assert dash["diagnostic"]["target_score"] == 85
    assert any(item.get("priority") is True for item in dash["today_plan"])

    # 3. Student notifications center & mark read
    sn = client.get("/api/notifications", headers=s_headers)
    assert sn.status_code == 200
    assert sn.json()["unread_count"] >= 1
    assert any(i["kind"] == "diagnostic" for i in sn.json()["items"])

    sr = client.post("/api/notifications/read", headers=s_headers, json={})
    assert sr.status_code == 200
    assert sr.json()["unread_count"] == 0

    # 4. Student finishes a mock exam -> parent gets notification, mock_exams & 4-week dynamics
    ex_start = client.post(
        "/api/exams/start",
        headers=s_headers,
        json={"subject": "math", "exam_type": "ege"},
    )
    assert ex_start.status_code == 200
    exam_id = ex_start.json()["exam_id"]
    ex_tasks = ex_start.json()["tasks"]
    ex_sub = client.post(
        f"/api/exams/{exam_id}/submit",
        headers=s_headers,
        json={"answers": [{"task_id": t["id"], "answer": "0"} for t in ex_tasks]},
    )
    assert ex_sub.status_code == 200

    pn = client.get("/api/notifications", headers=p_headers)
    assert pn.status_code == 200
    assert pn.json()["unread_count"] >= 1
    kinds = {i["kind"] for i in pn.json()["items"]}
    assert "parent_weekly" in kinds
    assert "mock_exam" in kinds

    children = client.get("/api/parent/children", headers=p_headers).json()["children"]
    assert len(children) == 1
    child = children[0]
    assert "messages" not in child
    assert "tutor_messages" not in child
    assert len(child["weekly_dynamics"]) == 4
    assert len(child["mock_exams"]) >= 1
    assert child["mock_exams"][0]["subject"] == "math"


def test_sprint_exam_memo_and_parent_pace(client: TestClient):
    import uuid
    from datetime import date, timedelta

    uniq = uuid.uuid4().hex[:6]
    s_reg = client.post(
        "/api/auth/register",
        json={
            "name": "Ученик Спринт",
            "email": f"sprint_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "grade": 11,
            "exam_type": "ege",
            "consent_pdn": True,
            "consent_parent": True,
        },
    )
    assert s_reg.status_code == 200
    s_headers = _auth(s_reg.json()["token"])
    invite_code = s_reg.json()["user"]["invite_code"]

    # 1. Sprint start/submit
    sp = client.post("/api/sprint/start", headers=s_headers)
    assert sp.status_code == 200
    sp_tasks = sp.json()["tasks"]
    assert len(sp_tasks) == 5
    assert all("answer" not in t for t in sp_tasks)

    sp_sub = client.post(
        "/api/sprint/submit",
        headers=s_headers,
        json={"answers": [{"task_id": t["id"], "answer": "0"} for t in sp_tasks]},
    )
    assert sp_sub.status_code == 200
    assert sp_sub.json()["total"] == 5

    # 2. Full mock exam mode (18 tasks, 90 min)
    ex_full = client.post(
        "/api/exams/start",
        headers=s_headers,
        json={"subject": "math", "exam_type": "ege", "mode": "full"},
    )
    assert ex_full.status_code == 200
    assert ex_full.json()["time_limit_sec"] == 5400
    assert len(ex_full.json()["tasks"]) == 18

    # 3. Pre-exam memo strictly locked without exam_date / when far away
    memo_locked = client.get("/api/exam-memo", headers=s_headers).json()
    assert memo_locked["unlocked"] is False

    far_date = (date.today() + timedelta(days=30)).isoformat()
    r_far = client.patch("/api/profile", headers=s_headers, json={"exam_date": far_date})
    assert r_far.status_code == 200
    memo_far = client.get("/api/exam-memo", headers=s_headers).json()
    assert memo_far["unlocked"] is False

    # Attempt to cheat exam_date into <= 3 days window is rejected (anti-cheatsheet)
    cheat_date = (date.today() + timedelta(days=1)).isoformat()
    r_cheat = client.patch("/api/profile", headers=s_headers, json={"exam_date": cheat_date})
    assert r_cheat.status_code == 400

    # 4. Unlocked within 3 days via DB update (test both endpoint contract)
    from app.database import SessionLocal
    from app.models import User

    with SessionLocal() as db:
        u = db.get(User, s_reg.json()["user"]["id"])
        u.exam_date = date.today() + timedelta(days=2)
        db.commit()

    memo_open = client.get("/api/exam-memo", headers=s_headers).json()
    assert memo_open["unlocked"] is True
    assert len(memo_open["sections"]) == 4

    # 5. Photo check-part2 validation (invalid format handled gracefully without 500)
    bad_photo = client.post(
        "/api/tutor/check-part2",
        headers=s_headers,
        json={"subject": "math", "kim_number": "13", "image_base64": "data:image/gif;base64,R0lGODlhAQABAAAAACw="},
    )
    assert bad_photo.status_code == 200
    assert bad_photo.json()["provider"] == "ocr-preview"
    assert bad_photo.json()["score"] is None
    assert bad_photo.json()["verification_status"] == "unavailable"
    assert bad_photo.json()["requires_confirmation"] is False
    assert bad_photo.json()["ocr_provider"] == "ocr-invalid-format"

    # 6. Achievements progress bars
    gam = client.get("/api/gamification", headers=s_headers).json()
    assert len(gam["achievements"]) >= 1
    assert "progress_pct" in gam["achievements"][0]
    assert "progress_target" in gam["achievements"][0]

    # 7. Parent pace traffic light, 28-day heatmap, recent milestones
    p_reg = client.post(
        "/api/auth/register",
        json={
            "name": "Родитель 2.0",
            "email": f"par2_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "parent",
            "consent_pdn": True,
        },
    )
    p_headers = _auth(p_reg.json()["token"])
    client.post("/api/parent/link", headers=p_headers, json={"invite_code": invite_code})
    child = client.get("/api/parent/children", headers=p_headers).json()["children"][0]
    assert len(child["activity_heatmap"]) == 28
    assert child["pace_status"]["code"] in ("great", "on_track", "needs_support")
    assert isinstance(child["recent_milestones"], list)
    assert "messages" not in child


def test_tts_audit_funnel_and_feedback(client: TestClient):
    from app import tts_service

    # New pronunciation rules from 360-segment audit
    n1 = tts_service.normalize_speech_text("x₁ + x₂ = 5, A ∪ B, x ∈ ℝ, ½·h, ⊥", mascot="pifagor")
    assert "один" in n1 and "два" in n1 and "объединение" in n1 and "принадлежит" in n1 and "перпендикулярно" in n1
    n2 = tts_service.normalize_speech_text("for i in range(len(a)): if a and b or None:", mascot="bayt")
    assert "фор" in n2 and "рэйндж" in n2 and "лэн" in n2 and "нан" in n2

    # Admin funnel endpoint
    adm_tok = client.post("/api/auth/demo-login", json={"role": "admin"}).json()["token"]
    fn = client.get("/api/admin/funnel", headers=_auth(adm_tok))
    assert fn.status_code == 200
    assert "students_total" in fn.json()
    assert "mock_exams_finished" in fn.json()

    # Student beta feedback saved
    st_tok = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    fb = client.post(
        "/api/feedback",
        headers=_auth(st_tok),
        json={"rating": 5, "area": "lectures", "message": "Крутой lip-sync и KaTeX!"},
    )
    assert fb.status_code == 200
    assert fb.json()["ok"] is True


def test_audit_p0_p1_security_fixes(client: TestClient, monkeypatch):
    from app.config import settings

    # 1. Valid PNG photo upload in check-part2 must NOT crash with HTTP 500
    st_tok = client.post("/api/auth/demo-login", json={"role": "student"}).json()["token"]
    st_h = _auth(st_tok)
    tiny_png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
    p_res = client.post(
        "/api/tutor/check-part2",
        headers=st_h,
        json={"subject": "math", "kim_number": "13", "image_base64": tiny_png},
    )
    assert p_res.status_code == 200
    assert p_res.json()["blocked_cheatsheet"] is False

    # 2. Sandbox blocks format() / .format() / .mro() escapes
    s1 = client.post("/api/code/run", headers=st_h, json={"code": 'print("{0.__class__}".format(1))'}).json()
    assert s1["ok"] is False
    s2 = client.post("/api/code/run", headers=st_h, json={"code": "print(int.mro())"}).json()
    assert s2["ok"] is False

    # 3. 152-FZ anonymizer masks intro names and schools
    masked = anonymize_text("Меня зовут Иванов Пётр, школа №1543, пиши test@mail.ru")
    assert "Иванов" not in masked
    assert "1543" not in masked
    assert "test@mail.ru" not in masked

    # 4. confirm-demo strictly blocked when ENABLE_DEMO_LOGIN=False
    ord_res = client.post(
        "/api/orders",
        headers=st_h,
        json={"tariff_code": "math_1m", "payment_method": "sbp"},
    )
    assert ord_res.status_code == 200
    oid = ord_res.json()["order"]["id"]
    monkeypatch.setattr(settings, "ENABLE_DEMO_LOGIN", False)
    cd_res = client.post(f"/api/orders/{oid}/confirm-demo", headers=st_h)
    assert cd_res.status_code == 403


def test_alembic_upgrade_head_on_fresh_sqlite(tmp_path):
    from pathlib import Path

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, inspect, text

    backend_root = Path(__file__).resolve().parents[1]
    db_file = tmp_path / "alembic_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    # First run creates schema and stamps revision; second run confirms idempotency.
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")

    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        for required in (
            "alembic_version",
            "users",
            "topics",
            "tasks",
            "mock_exams",
            "notifications",
            "rate_limit_events",
            "bookmarks",
            "beta_password_resets",
        ):
            assert required in tables, f"Missing table: {required}"
        user_cols = {c["name"] for c in inspect(engine).get_columns("users")}
        assert "route_prefs" in user_cols
        with engine.connect() as conn:
            ver = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert ver == "0010_cost_categories"
    finally:
        engine.dispose()


def test_persistent_db_rate_limiter(client: TestClient):
    import uuid

    from fastapi import HTTPException
    from sqlalchemy import func, select

    from app.models import RateLimitEvent
    from app.security import check_rate_limit

    bucket = f"pytest_rl_{uuid.uuid4().hex[:6]}"
    check_rate_limit(bucket, 2, 60)
    check_rate_limit(bucket, 2, 60)

    with SessionLocal() as db:
        cnt = db.execute(
            select(func.count(RateLimitEvent.id)).where(RateLimitEvent.bucket == bucket)
        ).scalar_one()
    assert cnt == 2

    with pytest.raises(HTTPException) as exc_info:
        check_rate_limit(bucket, 2, 60)
    assert exc_info.value.status_code == 429


def test_personal_route_and_transition_advice(client: TestClient):
    import uuid
    from datetime import date, timedelta

    uniq = uuid.uuid4().hex[:6]
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Ученик Маршрут",
            "email": f"route_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "grade": 11,
            "exam_type": "ege",
            "consent_pdn": True,
            "consent_parent": True,
        },
    )
    assert reg.status_code == 200
    h = _auth(reg.json()["token"])

    # 1. Dashboard contains personal_route
    dash = client.get("/api/dashboard", headers=h)
    assert dash.status_code == 200
    route = dash.json()["personal_route"]
    assert route["enabled"] is True
    assert route["intensity"] == "normal"
    assert len(route["today_steps"]) >= 3
    for s_item in route["today_steps"]:
        for key in ("step_num", "category", "cta_label", "progress_label", "done", "is_current"):
            assert key in s_item
    assert route["today_steps"][0]["kind"] == "lecture"
    assert "Изучить" in route["today_steps"][0]["title"]
    assert route["today_steps"][0]["is_current"] is True
    assert len(route["sequence"]) >= 3
    assert "Твоя цель" in route["mascot_intro"]

    # 2. Update goal, date (+143 days), and intensity=intense
    exam_d = (date.today() + timedelta(days=143)).isoformat()
    pref = client.patch(
        "/api/route/preferences",
        headers=h,
        json={"target_score": 85, "exam_date": exam_d, "intensity": "intense"},
    )
    assert pref.status_code == 200
    r2 = pref.json()["personal_route"]
    assert r2["target_score"] == 85
    assert r2["days_left"] == 143
    assert r2["intensity"] == "intense"
    assert len(r2["today_steps"]) == 5
    assert "143 дня" in r2["mascot_intro"]

    # 3. Anti-cheat guard blocks jumping exam_date to tomorrow
    bad_d = (date.today() + timedelta(days=1)).isoformat()
    assert client.patch("/api/route/preferences", headers=h, json={"exam_date": bad_d}).status_code == 400

    # 4. Skip & unskip topic
    first_tid = r2["sequence"][0]["topic_id"]
    sk = client.post("/api/route/skip", headers=h, json={"topic_id": first_tid, "skip": True})
    assert sk.status_code == 200
    assert any(x["topic_id"] == first_tid for x in sk.json()["personal_route"]["skipped_topics"])
    assert all(x["topic_id"] != first_tid for x in sk.json()["personal_route"]["sequence"])

    unsk = client.post("/api/route/skip", headers=h, json={"topic_id": first_tid, "skip": False})
    assert unsk.status_code == 200
    assert all(x["topic_id"] != first_tid for x in unsk.json()["personal_route"]["skipped_topics"])

    # 5. Swap step_practice topic
    alt_tid = unsk.json()["personal_route"]["available_alternatives"][1]["topic_id"]
    sw = client.post("/api/route/swap-step", headers=h, json={"step_id": "step_practice", "topic_id": alt_tid})
    assert sw.status_code == 200
    prac = next(s for s in sw.json()["personal_route"]["today_steps"] if s["id"] == "step_practice")
    assert prac["topic_id"] == alt_tid

    # 6. Reorder sequence
    seq_ids = [x["topic_id"] for x in sw.json()["personal_route"]["sequence"]]
    reversed_head = [seq_ids[1], seq_ids[0]] + seq_ids[2:]
    ro = client.post("/api/route/reorder", headers=h, json={"topic_ids": reversed_head})
    assert ro.status_code == 200
    assert ro.json()["personal_route"]["sequence"][0]["topic_id"] == seq_ids[1]

    # 7. Disable and re-enable recommendations
    dis = client.patch("/api/route/preferences", headers=h, json={"enabled": False})
    assert dis.status_code == 200
    assert dis.json()["personal_route"]["enabled"] is False
    assert dis.json()["personal_route"]["today_steps"] == []

    # 8. AI transition confirmation advice
    adv = client.post("/api/route/transition-advice", headers=h, json={"current_topic_id": "math-1"})
    assert adv.status_code == 200
    body = adv.json()
    assert body["mascot"] == "pifagor"
    assert "уверен" in body["headline"].lower()
    assert len(body["science_bullets"]) == 3
    assert body["current_topic"]["id"] == "math-1"
    assert body["next_topic"] is not None
    assert len(body["advice_md"]) >= 40


def test_onboarding_inline_practice_and_mistakes_journal(client: TestClient):
    import uuid

    uniq = uuid.uuid4().hex[:6]
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Новичок Онбординг",
            "email": f"onb_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "grade": 11,
            "exam_type": "ege",
            "consent_pdn": True,
            "consent_parent": True,
        },
    )
    assert reg.status_code == 200
    h = _auth(reg.json()["token"])

    # 1. Fresh student starts with onboarding_done = False
    dash = client.get("/api/dashboard", headers=h).json()
    assert dash["personal_route"]["onboarding_done"] is False
    assert dash["personal_route"]["open_mistakes_count"] == 0

    # Complete onboarding preferences
    pref = client.patch(
        "/api/route/preferences",
        headers=h,
        json={
            "onboarding_done": True,
            "exam_type": "ege",
            "subjects": ["math", "inf"],
            "target_score": 90,
            "intensity": "normal",
        },
    )
    assert pref.status_code == 200
    assert pref.json()["personal_route"]["onboarding_done"] is True
    assert pref.json()["personal_route"]["target_score"] == 90

    # 2. Topic detail includes 3 inline practice_tasks (no leaked answers)
    detail = client.get("/api/topics/math-1", headers=h)
    assert detail.status_code == 200
    ptasks = detail.json()["practice_tasks"]
    assert len(ptasks) == 3
    assert all("answer" not in t for t in ptasks)

    # 3. Wrong attempt shows up in /api/mistakes?status=open
    task_id = ptasks[0]["id"]
    bad = client.post(f"/api/tasks/{task_id}/attempt", headers=h, json={"answer": "__wrong_val__"})
    assert bad.status_code == 200
    assert bad.json()["correct"] is False

    m_open = client.get("/api/mistakes?status=open", headers=h)
    assert m_open.status_code == 200
    assert m_open.json()["open_count"] == 1
    assert m_open.json()["resolved_count"] == 0
    assert m_open.json()["items"][0]["task_id"] == task_id
    assert m_open.json()["items"][0]["resolved"] is False

    # 4. Correct retry resolves the mistake
    with SessionLocal() as db:
        expected = db.get(Task, task_id).answer
    good = client.post(f"/api/tasks/{task_id}/attempt", headers=h, json={"answer": expected})
    assert good.status_code == 200
    assert good.json()["correct"] is True

    m_all = client.get("/api/mistakes", headers=h).json()
    assert m_all["open_count"] == 0
    assert m_all["resolved_count"] == 1
    assert m_all["items"][0]["resolved"] is True


def test_progress_insights_bookmarks_and_weekly_challenges(client: TestClient):
    import uuid

    uniq = uuid.uuid4().hex[:6]
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Ученик Спринт5",
            "email": f"sp5_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "grade": 11,
            "exam_type": "ege",
            "consent_pdn": True,
            "consent_parent": True,
        },
    )
    assert reg.status_code == 200
    h = _auth(reg.json()["token"])

    # 1. Dashboard includes progress_insights and weekly_challenges
    dash = client.get("/api/dashboard", headers=h).json()
    ins = dash["progress_insights"]
    assert len(ins["weekly_dynamics"]) == 4
    assert "score_math" in ins["weekly_dynamics"][0]
    assert len(ins["kim_heatmap"]) >= 1
    assert isinstance(ins["top_boosters"], list)
    assert len(ins["summary_text"]) >= 10

    wc = dash["weekly_challenges"]
    assert len(wc["items"]) == 3

    # 2. Bookmarks CRUD (task + lecture note + update + delete)
    b1 = client.post(
        "/api/bookmarks",
        headers=h,
        json={"kind": "lecture", "ref_id": "math-1", "topic_id": "math-1", "title": "Квадратные", "note": "D = b^2 - 4ac"},
    )
    assert b1.status_code == 200
    bm_id = b1.json()["item"]["id"]
    assert "lecture:math-1" in b1.json()["ref_keys"]

    b1_upd = client.post(
        "/api/bookmarks",
        headers=h,
        json={"kind": "lecture", "ref_id": "math-1", "topic_id": "math-1", "title": "Квадратные", "note": "Виет работает для a=1"},
    )
    assert b1_upd.status_code == 200
    assert b1_upd.json()["item"]["note"] == "Виет работает для a=1"

    blist = client.get("/api/bookmarks?kind=lecture", headers=h).json()
    assert len(blist["items"]) == 1
    assert blist["items"][0]["note"] == "Виет работает для a=1"

    bdel = client.delete(f"/api/bookmarks/{bm_id}", headers=h)
    assert bdel.status_code == 200
    assert "lecture:math-1" not in bdel.json()["ref_keys"]

    # 3. Gamification includes weekly_challenges & claiming incomplete returns 400
    gam = client.get("/api/gamification", headers=h).json()
    assert len(gam["weekly_challenges"]["items"]) == 3
    bad_claim = client.post("/api/challenges/claim", headers=h, json={"code": "wk_no_hint_15"})
    assert bad_claim.status_code == 400


def test_external_audit_fixes_bs05_bs21_bs23_bs24(client: TestClient):
    import uuid

    from app.llm_gateway import _builtin_mascot_reply
    from app.models import TestSubmission

    # 1. BS-05: Unified tariffs catalog (no 6m plan)
    t_res = client.get("/api/tariffs")
    assert t_res.status_code == 200
    t_data = t_res.json()
    t_list = t_data["tariffs"] if isinstance(t_data, dict) else t_data
    t_map = {t["code"]: t["price_rub"] for t in t_list}
    assert t_map["math_1m"] == 890
    assert t_map["inf_1m"] == 890
    assert t_map["bundle_1m"] == 1490
    assert t_map["bundle_3m"] == 4020
    assert t_map["bundle_12m"] == 14300
    assert t_map["booster"] == 190
    assert all("6m" not in k for k in t_map)

    # 2. BS-10, BS-11: OGE registration with grade 9, target_score=4, and landing diag draft
    uniq = uuid.uuid4().hex[:6]
    reg_s = client.post(
        "/api/auth/register",
        json={
            "name": "Ученик ОГЭ",
            "email": f"audit_oge_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "grade": 9,
            "exam_type": "oge",
            "subjects": ["math", "inf"],
            "target_score": 4,
            "consent_pdn": True,
            "consent_parent": True,
            "diag": {
                "exam_type": "oge",
                "subjects": ["math", "inf"],
                "target": 4,
                "score_pct": 100,
                "weak_topics": [],
            },
        },
    )
    assert reg_s.status_code == 200
    s_user = reg_s.json()["user"]
    s_h = _auth(reg_s.json()["token"])

    # 3. BS-21: Separate per-subject boosters with low_confidence & attempts_count
    dash = client.get("/api/dashboard", headers=s_h).json()
    by_subj = dash["progress_insights"]["by_subject"]
    assert "math" in by_subj and "inf" in by_subj
    for subj_key in ("math", "inf"):
        sb = by_subj[subj_key]
        assert "attempts_count" in sb
        assert "low_confidence" in sb
        assert sb["low_confidence"] is True
        for b in sb["top_boosters"]:
            assert b["subject"] == subj_key

    # 4. BS-23: Accurate math phrasing in builtin tutor reply
    reply = _builtin_mascot_reply("math", "объясни дискриминант")
    assert "неотрицательно" in reply
    assert "всегда положительно" not in reply

    # 5. BS-24: Parent pace_status tightened + Russian pluralization + no SM-2
    reg_p = client.post(
        "/api/auth/register",
        json={
            "name": "Родитель Аудит",
            "email": f"audit_par_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "parent",
            "consent_pdn": True,
        },
    )
    assert reg_p.status_code == 200
    p_h = _auth(reg_p.json()["token"])
    link_res = client.post(
        "/api/parent/link",
        headers=p_h,
        json={"invite_code": s_user["invite_code"]},
    )
    assert link_res.status_code == 200

    with SessionLocal() as db:
        db.add(
            TestSubmission(
                user_id=s_user["id"],
                topic_id="math-1",
                score_pct=80,
                passed=True,
                total=5,
                correct_count=4,
            )
        )
        db.commit()

    ch_res = client.get("/api/parent/children", headers=p_h)
    assert ch_res.status_code == 200
    child = ch_res.json()["children"][0]
    pace = child["pace_status"]
    assert "active_days_28" in pace and "active_days_7" in pace
    assert pace["code"] != "great"
    assert "SM-2" not in pace["hint"]
    wr_text = child["weekly_report"]["summary_text"]
    assert "1 проверка знаний" in wr_text
    assert "1 контрольных" not in wr_text


def test_re_audit_r01_r07_r08_r11_r13_r16(client: TestClient):
    from datetime import date, timedelta
    from uuid import uuid4
    from app.helpers import evaluate_typed_answer
    from app.models import User

    # R01: /api/health and /api/meta/version report version & catalog without PII
    h_res = client.get("/api/health")
    assert h_res.status_code == 200
    assert h_res.json().get("version")
    v_res = client.get("/api/meta/version")
    assert v_res.status_code == 200
    v_data = v_res.json()
    assert v_data.get("version")
    assert v_data["catalog"]["topics_total"] == 52
    assert "email" not in str(v_data).lower()

    # R07: Unified typed answer evaluator matrix
    assert evaluate_typed_answer("0,50", "0.5")["ok"] is True
    assert evaluate_typed_answer("1/3", "1/3|0.33")["ok"] is True
    assert evaluate_typed_answer("(6; -5)", "(-5; 6)", answer_type="ordered_pair")["ok"] is False
    assert evaluate_typed_answer("(-5; 6)", "(-5; 6)", answer_type="ordered_pair")["ok"] is True
    assert evaluate_typed_answer("1", "001", answer_type="code")["ok"] is False
    assert evaluate_typed_answer("001", "001", answer_type="code")["ok"] is True
    assert evaluate_typed_answer("false", "False")["ok"] is True

    # Fresh OGE student for R08, R11, R13, R16
    uniq = uuid4().hex[:8]
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "ОГЭ Аудит",
            "email": f"oge_reaudit_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "exam_type": "oge",
            "subjects": ["math"],
            "target_score": 4,
            "consent_pdn": True,
        },
    )
    assert reg.status_code == 200
    token = reg.json()["token"]
    uid = reg.json()["user"]["id"]
    headers = _auth(token)

    # R16: Untested student gets predicted_untested=True, 0 scores, empty weak_topics
    dash = client.get("/api/dashboard", headers=headers).json()
    assert dash["stats"]["predicted_untested"] == {"math": True, "inf": True}
    assert dash["stats"]["predicted_scores"] == {"math": 0, "inf": 0}
    assert dash["stats"].get("weak_topics", []) == []

    # R16: Exam memo log formula includes c>0 when unlocked (exam_date = today + 1)
    with SessionLocal() as db:
        u = db.get(User, uid)
        u.exam_date = date.today() + timedelta(days=1)
        db.commit()
    memo = client.get("/api/exam-memo", headers=headers).json()
    assert memo["unlocked"] is True
    memo_text = str(memo["sections"])
    assert "c>0" in memo_text or "c > 0" in memo_text

    # R13: Inline practice tasks do not overlap with control test tasks
    topic_res = client.get("/api/topics/oge-math-1", headers=headers)
    assert topic_res.status_code == 200
    inline_ids = {t["id"] for t in topic_res.json()["practice_tasks"]}
    assert len(inline_ids) >= 1
    test_res = client.get("/api/topics/oge-math-1/test", headers=headers)
    assert test_res.status_code == 200
    test_ids = {t["id"] for t in test_res.json()["tasks"]}
    assert inline_ids.isdisjoint(test_ids), f"Overlap: {inline_ids & test_ids}"

    # R11: OGE diagnostic target_score=4 stays 4 (never multiplied by 18)
    some_tid = next(iter(inline_ids))
    d_res = client.post(
        "/api/diagnostic/submit",
        headers=headers,
        json={
            "exam_type": "oge",
            "target_score": 4,
            "hours_per_week": 5,
            "answers": [{"task_id": next(iter(test_ids)), "answer": "wrong"}],
        },
    )
    assert d_res.status_code == 200
    assert d_res.json()["diag"]["target_score"] == 4

    # R08: Server-side hint tracking enforces +1 instead of +2 even if client sends used_hints=0
    with SessionLocal() as db:
        task_obj = db.get(Task, some_tid)
        expected_ans = task_obj.answer
    hint_res = client.post(f"/api/tasks/{some_tid}/hint", headers=headers, json={"step": 1})
    assert hint_res.status_code == 200
    att_res = client.post(
        f"/api/tasks/{some_tid}/attempt",
        headers=headers,
        json={"answer": expected_ans, "used_hints": 0},
    )
    assert att_res.status_code == 200
    assert att_res.json()["correct"] is True
    assert att_res.json()["bonus_awarded"] == 1


def test_re_audit_r02_and_oge_math_12_lectures():
    from app.lectures import LECTURES

    # R02 P0 lecture cards
    assert get_lecture("math-5")["segments"][6]["check"]["answer"] == "1/3"

    inf1_code = get_lecture("inf-1")["segments"][9]["formula_or_code"]
    assert "\n" in inf1_code and "print(" in inf1_code

    assert get_lecture("inf-3")["segments"][7]["check"]["answer"] == "False"
    assert "КИМ №13" not in str(get_lecture("inf-6")["segments"][2])

    inf7_code = get_lecture("inf-7")["segments"][6]["formula_or_code"]
    ns: dict = {}
    exec(inf7_code, ns)
    assert [s for s in range(1, ns["T"]) if ns["f"](s) == -1] == [14]
    assert [s for s in range(1, ns["T"]) if ns["f"](s) == 2] == [7, 13]

    assert "212" in str(get_lecture("oge-inf-5")["segments"][3:5])

    oge12_str = " ".join(
        f"{s.get('title', '')} {s.get('speech', '')} {s.get('formula_or_code', '')} {s.get('problem_statement', '')} {s.get('alt_simpler', '')} {s.get('alt_example', '')}"
        for s in get_lecture("oge-inf-12")["segments"]
    )
    assert "15.1" not in oge12_str and "15.2" not in oge12_str

    oge10_str = str(get_lecture("oge-math-10")["segments"][1:3]).lower()
    assert "параллелограмм" in oge10_str
    assert "(-2; 0)" in oge10_str or "(-2;0)" in oge10_str

    # All 12 rewritten OGE Math lectures
    for i in range(1, 13):
        tid = f"oge-math-{i}"
        segs = get_lecture(tid)["segments"]
        assert len(segs) >= 7, f"{tid}: {len(segs)} segs"
        words = sum(len(str(s.get("speech", "")).split()) for s in segs)
        assert words >= 400, f"{tid}: only {words} words"
        for s in segs:
            fc = str(s.get("formula_or_code", ""))
            assert "√(" not in fc, f"{tid}/{s['id']} has raw √("
            lines = [ln for ln in fc.split("\n") if ln.strip()]
            cues = s.get("line_cues")
            if cues is not None:
                assert len(cues) == len(lines), f"{tid}/{s['id']} line_cues mismatch"
        assert any(("\\dfrac" in str(s.get("formula_or_code", "")) or "\\sqrt" in str(s.get("formula_or_code", ""))) for s in segs)
        titles = " ".join(str(s.get("title", "")).lower() for s in segs)
        assert "лёгк" in titles or "легк" in titles, f"{tid} missing easy OGE example"
        assert "сложн" in titles or "повышен" in titles, f"{tid} missing hard OGE example"

    # Every mini-check across all 52 topics has hint/step_hint/explanation
    for tid, lec in LECTURES.items():
        for s in lec["segments"]:
            chk = s.get("check") or {}
            if chk:
                assert (chk.get("hint") or chk.get("explanation") or chk.get("step_hint")), f"{tid}/{s['id']} empty check feedback"


def test_worked_examples_by_complexity_and_token_cues():
    import random
    import re
    from app.generators_kim48 import _gen_math13
    from app.lectures import LECTURES

    # 1. inf-1 Block 1 explicit token_cues for word-synced highlighting
    s1 = LECTURES["inf-1"]["segments"][0]
    tokens = [c["token"] for c in s1.get("token_cues", [])]
    for needed in ("for", "i", "in", "range", ":", "__indent__", "print"):
        assert needed in tokens, f"inf-1-s1 missing token cue {needed!r}"

    # 2. All 52 lectures have 2/3/4 worked examples matching complexity tier
    tiers = {"basic": 0, "medium": 0, "high": 0}
    for tid, lec in LECTURES.items():
        segs = lec["segments"]
        ex = [s for s in segs if s.get("segment_role") == "worked_example"]
        tier = lec.get("complexity_tier")
        expected_k = lec.get("worked_examples_count")
        assert tier in tiers, f"{tid} bad tier {tier}"
        tiers[tier] += 1
        assert expected_k == {"basic": 2, "medium": 3, "high": 4}[tier]
        assert len(ex) == expected_k, f"{tid}: {len(ex)} != {expected_k}"
        for idx, s in enumerate(ex, 1):
            assert s.get("example_num") == idx
            assert s.get("example_total") == expected_k
            assert s.get("problem_statement"), f"{tid}/{s['id']} missing problem_statement"
    assert tiers == {"basic": 24, "medium": 22, "high": 6}

    # 3. Specific track checks
    assert len([s for s in LECTURES["inf-1"]["segments"] if s.get("segment_role") == "worked_example"]) == 3
    assert len([s for s in LECTURES["math-13"]["segments"] if s.get("segment_role") == "worked_example"]) == 4
    assert len([s for s in LECTURES["oge-inf-1"]["segments"] if s.get("segment_role") == "worked_example"]) == 2

    # 4. _gen_math13 compound interest produces exact integer totals
    for seed in range(50):
        t = _gen_math13(1, random.Random(seed))
        m = re.search(r"положили `(\d+)`.*?под `(\d+)%`.*?через `(\d+)`", t["statement_md"])
        s_val, r_val, years = map(int, m.groups())
        exact = s_val * ((100 + r_val) ** years) / (100 ** years)
        assert exact == int(exact) == int(t["answer"]), f"Non-exact math-13: {s_val}, {r_val}%, {years}y"


def test_tts_normalization_and_52_lecture_sync():
    """Verify TTS v4 normalization (0 unpronounced symbols, preserved stress '+') & 52-lecture sync cues."""
    import re

    from app import tts_service
    from app.lectures import LECTURES

    # Python power '**' must be converted BEFORE Markdown bold stripping
    n_pow = tts_service.normalize_speech_text("int(n**0.5) + 1 и n % d == 0", mascot="bayt")
    assert "в степени" in n_pow
    assert "плюс" in n_pow
    assert "процент" in n_pow
    assert "двойное равно" in n_pow

    # Stress '+' before Russian vowels must NOT be converted into 'плюс'
    n_stress = tts_service.normalize_speech_text("дискриминант равен b² - 4ac, $\\dfrac{1}{3}$", mascot="pifagor")
    assert "дискримин+ант" in n_stress
    assert "дискриминплюс" not in n_stress
    assert "делить на" in n_stress

    sym_re = re.compile(r"[=/*^%\\_{}\[\]<>|≈≠≤≥²³⁴√±×÷∑∏∫¬≡∧∨&]")
    total_segs = 0
    for lid, lec in LECTURES.items():
        mascot = lec.get("mascot", "pifagor")
        for seg in lec["segments"]:
            total_segs += 1
            norm = tts_service.normalize_speech_text(seg.get("speech", ""), mascot=mascot)
            ns = re.sub(r"\+(?=[аеёиоуыэюяАЕЁИОУЫЭЮЯ])", "", norm)
            assert not sym_re.findall(ns) and "+" not in ns, f"{lid}/{seg['id']} leftover symbol: {ns[:160]}"
            if mascot == "pifagor":
                assert not re.findall(r"\b[A-Za-z]+\b", ns), f"{lid}/{seg['id']} leftover Latin: {ns[:160]}"

            lc = seg.get("line_cues") or []
            foc = str(seg.get("formula_or_code") or "").strip()
            lines = [ln for ln in foc.splitlines() if ln.strip()][:10]
            if lines:
                assert len(lc) == len(lines), f"{lid}/{seg['id']} line_cues len mismatch"
                assert all(lc[i] >= lc[i - 1] for i in range(1, len(lc))), f"{lid}/{seg['id']} non-monotonic line_cues"
            sc = seg.get("subtitle_cues") or []
            assert sc, f"{lid}/{seg['id']} missing subtitle_cues"
            assert all(sc[i]["start_pct"] >= sc[i - 1]["start_pct"] for i in range(1, len(sc)))

    assert total_segs == 484

    # Video regression check (math-1-s1): intro gate holds spotlight quiet until ~27%, Line 2 waits until ~73%
    m1s1 = LECTURES["math-1"]["segments"][0]
    assert m1s1["intro_end_pct"] >= 20.0
    assert m1s1["line_cues"][1] >= 65.0
    assert m1s1["line_cues"][2] > m1s1["line_cues"][1]

    # Multi-step example check (math-1-s3): D, x1, x2 align with spoken transitions
    m1s3 = LECTURES["math-1"]["segments"][2]
    assert 22.0 <= m1s3["line_cues"][1] <= 34.0
    assert 65.0 <= m1s3["line_cues"][2] <= 80.0
    assert m1s3["line_cues"][3] > m1s3["line_cues"][2]


def test_mp3_timings_bonus_caps_and_two_subject_route(client: TestClient):
    """Verify bounded math/inf cues, X-TTS-Timings payload, anti-farming bonus caps & 2-subject route."""
    import base64
    import json
    import uuid

    from app.lectures import LECTURES
    from app.tts_service import _build_timings_payload, _split_text_chunks

    # 1. Bounded reading windows on math-1-s1 & inf-1-s1
    m1s1 = LECTURES["math-1"]["segments"][0]
    m1_l0 = m1s1["math_cues"][0]["items"]
    assert len(m1_l0) >= 4
    assert all(it["pct"] < 46.0 for it in m1_l0), f"Line 0 math terms stretched into commentary: {m1_l0}"

    inf1s1 = LECTURES["inf-1"]["segments"][0]
    assert len(inf1s1["token_cues"]) >= 9
    assert all("pct" in c for c in inf1s1["token_cues"])
    assert 50.0 <= inf1s1["line_cues"][1] <= 66.0
    assert inf1s1["line_cues"][2] >= 72.0

    # 2. Per-sentence chunking & timings payload structure
    parts = _split_text_chunks("Привет! Как дела? Решим уравнение.", max_len=130, per_sentence=True)
    assert len(parts) == 3
    timings = _build_timings_payload(parts, [1000, 1200, 1800])
    assert timings["d"] == 4000
    assert len(timings["c"]) == 3
    encoded = base64.urlsafe_b64encode(json.dumps(timings, ensure_ascii=False).encode("utf-8")).decode("ascii")
    assert len(encoded) < 2048

    # 3. Two-subject student gets BOTH math & inf across light, normal, intense
    uniq = uuid.uuid4().hex[:6]
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Два Предмета",
            "email": f"twosubj_{uniq}@bezshpor.local",
            "password": "Password123!",
            "role": "student",
            "grade": 11,
            "exam_type": "ege",
            "subjects": ["math", "inf"],
            "consent_pdn": True,
            "consent_parent": True,
        },
    )
    assert reg.status_code == 200
    h = _auth(reg.json()["token"])

    for intensity, min_len in [("light", 3), ("normal", 4), ("intense", 5)]:
        pr = client.patch("/api/route/preferences", headers=h, json={"intensity": intensity}).json()["personal_route"]
        steps = pr["today_steps"]
        assert len(steps) == min_len, f"{intensity}: expected {min_len}, got {len(steps)}"
        subjs = {s["subject"] for s in steps}
        assert subjs == {"math", "inf"}, f"{intensity}: expected both math & inf, got {subjs}"

    # 4. Mock exam anti-farming: <50% gives 0; first >=50% gives 15; second >=50% same day gives 0
    ex_low = client.post("/api/exams/start", headers=h, json={"subject": "math", "exam_type": "ege"}).json()
    res_low = client.post(
        f"/api/exams/{ex_low['exam_id']}/submit",
        headers=h,
        json={"answers": [{"task_id": t["id"], "answer": "__wrong__"} for t in ex_low["tasks"]]},
    ).json()
    assert res_low["bonus_awarded"] == 0

    ex_ok1 = client.post("/api/exams/start", headers=h, json={"subject": "math", "exam_type": "ege"}).json()
    with SessionLocal() as db:
        ans1 = {t["id"]: db.get(Task, t["id"]).answer for t in ex_ok1["tasks"]}
    res_ok1 = client.post(
        f"/api/exams/{ex_ok1['exam_id']}/submit",
        headers=h,
        json={"answers": [{"task_id": t["id"], "answer": ans1[t["id"]] if i < 6 else "__wrong__"} for i, t in enumerate(ex_ok1["tasks"])]},
    ).json()
    assert res_ok1["bonus_awarded"] == 15

    ex_ok2 = client.post("/api/exams/start", headers=h, json={"subject": "inf", "exam_type": "ege"}).json()
    with SessionLocal() as db:
        ans2 = {t["id"]: db.get(Task, t["id"]).answer for t in ex_ok2["tasks"]}
    res_ok2 = client.post(
        f"/api/exams/{ex_ok2['exam_id']}/submit",
        headers=h,
        json={"answers": [{"task_id": t["id"], "answer": ans2[t["id"]] if i < 6 else "__wrong__"} for i, t in enumerate(ex_ok2["tasks"])]},
    ).json()
    assert res_ok2["bonus_awarded"] == 0








