from __future__ import annotations

import logging
import secrets
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Any, Literal

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.code_sandbox import run_python_sandbox
from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.generators import generate_batch_for_topic, generate_task
from app.lectures import get_lecture
from app.llm_gateway import (
    MASCOT_META,
    answer_site_assistant,
    ask_mascot,
    check_part2_solution,
    extract_text_from_image_b64,
)
from app.models import (
    Achievement,
    AnalyticsEvent,
    Attempt,
    BonusLedger,
    Lead,
    LectureCompletion,
    MockExam,
    Notification,
    Order,
    ParentLink,
    SpacedReview,
    Subscription,
    Task,
    TestSubmission,
    Topic,
    TutorMessage,
    User,
    UserAchievement,
    utcnow,
)
from app.security import (
    check_rate_limit,
    create_access_token,
    generate_code,
    get_current_user,
    get_optional_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.seed import seed_database
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)

REVIEW_INTERVALS = [1, 3, 7, 14, 30]

TARIFFS: list[dict[str, Any]] = [
    {
        "code": "math_1m",
        "title": "Математика — 1 месяц",
        "price_rub": 890,
        "duration_days": 30,
        "subjects": ["math"],
        "messages_limit": 300,
        "part2_limit": 30,
        "voice_minutes_limit": 25,
        "is_booster": False,
        "description": "ЕГЭ/ОГЭ с Котом Пифагором: лекции, банк задач, контрольные, 300 сообщений маскоту, 30 проверок ч.2, 25 мин голоса.",
    },
    {
        "code": "inf_1m",
        "title": "Информатика — 1 месяц",
        "price_rub": 890,
        "duration_days": 30,
        "subjects": ["inf"],
        "messages_limit": 300,
        "part2_limit": 30,
        "voice_minutes_limit": 25,
        "is_booster": False,
        "description": "ЕГЭ/ОГЭ с Бобром Байтом: лекции, Python-тренажёр, контрольные, 300 сообщений маскоту, 30 проверок ч.2, 25 мин голоса.",
    },
    {
        "code": "bundle_1m",
        "title": "Математика + Информатика — 1 месяц",
        "price_rub": 1490,
        "duration_days": 30,
        "subjects": ["math", "inf"],
        "messages_limit": 550,
        "part2_limit": 55,
        "voice_minutes_limit": 45,
        "is_booster": False,
        "popular": True,
        "description": "Главный пакет для поступления в IT: оба предмета, 550 сообщений маскотам, 55 проверок ч.2, 45 мин голоса.",
    },
    {
        "code": "bundle_3m",
        "title": "Математика + Информатика — 3 месяца (−10%)",
        "price_rub": 4020,
        "duration_days": 90,
        "subjects": ["math", "inf"],
        "messages_limit": 550,
        "part2_limit": 55,
        "voice_minutes_limit": 45,
        "is_booster": False,
        "description": "Выгодный пакет на 3 месяца с экономией 10%. Квоты обновляются ежемесячно.",
    },
    {
        "code": "bundle_12m",
        "title": "Математика + Информатика — 12 месяцев (−20%)",
        "price_rub": 14300,
        "duration_days": 365,
        "subjects": ["math", "inf"],
        "messages_limit": 550,
        "part2_limit": 55,
        "voice_minutes_limit": 45,
        "is_booster": False,
        "description": "Подготовка на весь учебный год до экзамена со скидкой 20%.",
    },
    {
        "code": "booster",
        "title": "Пакет «Бустер»",
        "price_rub": 190,
        "duration_days": 0,
        "subjects": [],
        "messages_limit": 0,
        "part2_limit": 30,
        "voice_minutes_limit": 30,
        "is_booster": True,
        "description": "+30 проверок 2-й части и +30 минут живого голоса к текущей подписке.",
    },
]
TARIFF_MAP = {t["code"]: t for t in TARIFFS}

PROMO_CODES = {
    "BEZSHPOR10": 10,
    "START10": 10,
    "FRIEND10": 10,
}


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(_app: FastAPI):
    if engine.dialect.name == "postgresql":
        with engine.connect() as lock_conn:
            lock_conn.execute(text("SELECT pg_advisory_lock(84729103)"))
            lock_conn.commit()
            try:
                Base.metadata.create_all(bind=engine)
                with SessionLocal() as db:
                    seed_database(db)
            finally:
                lock_conn.execute(text("SELECT pg_advisory_unlock(84729103)"))
                lock_conn.commit()
    else:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_database(db)
    yield


app = FastAPI(
    title="без Шпор API",
    version="1.0.0",
    description="Бэкенд ИИ-школы подготовки к ЕГЭ и ОГЭ по математике и информатике",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helpers & Serializers
# ---------------------------------------------------------------------------

def _unique_code(db: Session, model_col, prefix: str) -> str:
    for _ in range(20):
        candidate = generate_code(prefix=prefix, length=6)
        exists = db.scalar(select(model_col).where(model_col == candidate))
        if not exists:
            return candidate
    return f"{prefix}-{secrets.token_hex(4).upper()}"


def _new_ticket_number() -> str:
    return f"BS-{secrets.randbelow(900000) + 100000}"


def _serialize_user(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "grade": user.grade,
        "exam_type": user.exam_type,
        "subjects": user.subjects or ["math", "inf"],
        "target_score": user.target_score,
        "exam_date": user.exam_date.isoformat() if user.exam_date else None,
        "consent_pdn": user.consent_pdn,
        "consent_parent": user.consent_parent,
        "referral_code": user.referral_code,
        "invite_code": user.invite_code,
        "bonus_points": user.bonus_points,
        "streak_days": user.streak_days,
        "diag": user.diag,
        "created_at": user.created_at.isoformat(),
    }


def _get_active_subscription(db: Session, user_id: int) -> Subscription | None:
    now = utcnow()
    return db.scalar(
        select(Subscription)
        .where(
            Subscription.user_id == user_id,
            Subscription.status == "active",
            Subscription.expires_at > now,
        )
        .order_by(desc(Subscription.expires_at))
    )


def _serialize_subscription(sub: Subscription | None) -> dict[str, Any] | None:
    if not sub:
        return None
    return {
        "id": sub.id,
        "tariff_code": sub.tariff_code,
        "subjects": sub.subjects,
        "status": sub.status,
        "starts_at": sub.starts_at.isoformat(),
        "expires_at": sub.expires_at.isoformat(),
        "auto_renew": sub.auto_renew,
        "messages_limit": sub.messages_limit,
        "messages_used": sub.messages_used,
        "part2_limit": sub.part2_limit,
        "part2_used": sub.part2_used,
        "voice_minutes_limit": sub.voice_minutes_limit,
        "voice_minutes_used": sub.voice_minutes_used,
    }


def _get_quota(db: Session, user: User) -> dict[str, int]:
    sub = _get_active_subscription(db, user.id)
    if sub:
        return {
            "messages_used": sub.messages_used,
            "messages_limit": sub.messages_limit,
            "part2_used": sub.part2_used,
            "part2_limit": sub.part2_limit,
            "voice_minutes_used": sub.voice_minutes_used,
            "voice_minutes_limit": sub.voice_minutes_limit,
        }
    # Free trial quota: 15 tutor messages
    used_msgs = db.scalar(
        select(func.count(TutorMessage.id)).where(
            TutorMessage.user_id == user.id,
            TutorMessage.role == "user",
        )
    ) or 0
    return {
        "messages_used": used_msgs,
        "messages_limit": 15,
        "part2_used": 0,
        "part2_limit": 0,
        "voice_minutes_used": 0,
        "voice_minutes_limit": 0,
    }


def _serialize_order(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "order_number": order.order_number,
        "buyer_id": order.buyer_id,
        "beneficiary_id": order.beneficiary_id,
        "tariff_code": order.tariff_code,
        "tariff_title": order.tariff_title,
        "base_price_rub": order.base_price_rub,
        "discount_rub": order.discount_rub,
        "bonus_used": order.bonus_used,
        "final_price_rub": order.final_price_rub,
        "promo_code": order.promo_code,
        "payment_method": order.payment_method,
        "status": order.status,
        "auto_renew": order.auto_renew,
        "subscription_id": order.subscription_id,
        "receipt_demo": order.receipt_demo,
        "created_at": order.created_at.isoformat(),
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
    }


def _add_bonus(db: Session, user: User, amount: int, reason: str, description: str) -> None:
    if amount == 0:
        return
    user.bonus_points = max(0, (user.bonus_points or 0) + amount)
    db.add(BonusLedger(user_id=user.id, amount=amount, reason=reason, description=description))


def _unlock_achievement(db: Session, user_id: int, code: str) -> bool:
    ach = db.scalar(select(Achievement).where(Achievement.code == code))
    if not ach:
        return False
    exists = db.scalar(
        select(UserAchievement).where(
            UserAchievement.user_id == user_id,
            UserAchievement.achievement_id == ach.id,
        )
    )
    if exists:
        return False
    db.add(UserAchievement(user_id=user_id, achievement_id=ach.id))
    return True


def _touch_streak(user: User) -> None:
    today = date.today()
    if user.last_active_date == today:
        return
    if user.last_active_date == today - timedelta(days=1):
        user.streak_days = (user.streak_days or 0) + 1
    else:
        user.streak_days = 1
    user.last_active_date = today


def _normalize_token(raw: str) -> str:
    s = raw.strip().lower().replace(",", ".").replace(" ", "")
    s = s.replace("−", "-").replace("–", "-")
    if not s:
        return ""
    try:
        num = float(s)
        if num.is_integer():
            return str(int(num))
        # Trim trailing zeros
        return f"{num:.6f}".rstrip("0").rstrip(".")
    except ValueError:
        return s


def _answers_match(user_answer: str, expected_answer: str) -> bool:
    u_parts = [_normalize_token(p) for p in (user_answer or "").split(";")]
    e_parts = [_normalize_token(p) for p in (expected_answer or "").split(";")]
    u_parts = [p for p in u_parts if p]
    e_parts = [p for p in e_parts if p]
    if not u_parts or not e_parts:
        return False
    if len(u_parts) == 1 and len(e_parts) == 1:
        return u_parts[0] == e_parts[0]
    return sorted(u_parts) == sorted(e_parts)


def _compute_topic_progress(db: Session, user_id: int, topic: Topic) -> dict[str, Any]:
    lecture_done = db.scalar(
        select(LectureCompletion.id).where(
            LectureCompletion.user_id == user_id,
            LectureCompletion.topic_id == topic.id,
        )
    ) is not None

    attempts = list(
        db.scalars(
            select(Attempt).where(
                Attempt.user_id == user_id,
                Attempt.topic_id == topic.id,
            )
        )
    )
    solved_task_ids = {a.task_id for a in attempts if a.correct}
    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a.correct)
    accuracy_pct = round(correct_attempts / total_attempts * 100) if total_attempts else 0

    best_test = db.scalar(
        select(func.max(TestSubmission.score_pct)).where(
            TestSubmission.user_id == user_id,
            TestSubmission.topic_id == topic.id,
        )
    )
    passed_test = db.scalar(
        select(TestSubmission.id).where(
            TestSubmission.user_id == user_id,
            TestSubmission.topic_id == topic.id,
            TestSubmission.passed.is_(True),
        )
    ) is not None

    review = db.scalar(
        select(SpacedReview).where(
            SpacedReview.user_id == user_id,
            SpacedReview.topic_id == topic.id,
        )
    )

    progress_pct = 0
    if lecture_done:
        progress_pct += 30
    progress_pct += min(30, len(solved_task_ids) * 6)
    if passed_test:
        progress_pct += 40
    elif best_test:
        progress_pct += round(best_test * 0.4)
    progress_pct = min(100, progress_pct)

    return {
        "topic_id": topic.id,
        "subject": topic.subject,
        "exam_type": topic.exam_type,
        "title": topic.title,
        "description": topic.description,
        "kim_number": topic.kim_number,
        "mascot": topic.mascot,
        "is_free_trial": topic.is_free_trial,
        "estimated_minutes": topic.estimated_minutes,
        "lecture_completed": lecture_done,
        "solved_tasks": len(solved_task_ids),
        "attempts_total": total_attempts,
        "accuracy_pct": accuracy_pct,
        "best_test_score_pct": best_test,
        "test_passed": passed_test,
        "progress_pct": progress_pct,
        "next_review_at": review.next_review_at.isoformat() if review else None,
        "review_interval_days": review.interval_days if review else None,
    }


def _build_student_summary(db: Session, user: User) -> dict[str, Any]:
    attempts = list(db.scalars(select(Attempt).where(Attempt.user_id == user.id)))
    solved_total = len({a.task_id for a in attempts if a.correct})
    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a.correct)
    accuracy_pct = round(correct_attempts / total_attempts * 100) if total_attempts else 0

    tests_passed = db.scalar(
        select(func.count(func.distinct(TestSubmission.topic_id))).where(
            TestSubmission.user_id == user.id,
            TestSubmission.passed.is_(True),
        )
    ) or 0

    topics = list(db.scalars(select(Topic).order_by(Topic.subject, Topic.order_index)))
    topics_progress = [_compute_topic_progress(db, user.id, t) for t in topics]

    def _pred_score(subj: str) -> int:
        sub_topics = [tp for tp in topics_progress if tp["subject"] == subj]
        if not sub_topics:
            base = 45
        else:
            avg_prog = sum(tp["progress_pct"] for tp in sub_topics) / len(sub_topics)
            base = min(98, round(42 + avg_prog * 0.52))
        ege_exams = [
            e.scaled_score
            for e in finished_mock_exams
            if e.subject == subj and e.exam_type == "ege"
        ]
        if not ege_exams:
            return base
        avg_mock = sum(ege_exams) / len(ege_exams)
        mock_blend = 0.6 * ege_exams[0] + 0.4 * avg_mock
        return max(0, min(100, round(0.65 * base + 0.35 * mock_blend)))

    finished_mock_exams = list(
        db.scalars(
            select(MockExam)
            .where(MockExam.user_id == user.id, MockExam.status == "finished")
            .order_by(desc(MockExam.finished_at), desc(MockExam.id))
        )
    )

    weak_topics = [
        {
            "topic_id": tp["topic_id"],
            "title": tp["title"],
            "subject": tp["subject"],
            "progress_pct": tp["progress_pct"],
            "accuracy_pct": tp["accuracy_pct"],
        }
        for tp in sorted(topics_progress, key=lambda x: (x["progress_pct"], x["accuracy_pct"]))
        if tp["progress_pct"] < 70
    ][:3]

    return {
        "solved_total": solved_total,
        "accuracy_pct": accuracy_pct,
        "tests_passed": tests_passed,
        "mock_exams_count": len(finished_mock_exams),
        "streak_days": user.streak_days or 0,
        "bonus_points": user.bonus_points or 0,
        "predicted_scores": {
            "math": _pred_score("math"),
            "inf": _pred_score("inf"),
        },
        "topics_progress": topics_progress,
        "weak_topics": weak_topics,
    }


def _ensure_test_tasks(db: Session, topic_id: str) -> list[Task]:
    needed = {1: 4, 2: 3, 3: 2}
    chosen: list[Task] = []
    for diff in (1, 2, 3):
        existing = list(
            db.scalars(
                select(Task)
                .where(Task.topic_id == topic_id, Task.difficulty == diff, Task.is_active.is_(True))
                .order_by(Task.id)
                .limit(needed[diff])
            )
        )
        if len(existing) < needed[diff]:
            missing = needed[diff] - len(existing)
            batch = generate_batch_for_topic(topic_id, counts={diff: missing})
            for item in batch:
                new_t = Task(**item)
                db.add(new_t)
                db.flush()
                existing.append(new_t)
            db.commit()
        chosen.extend(existing[: needed[diff]])
    return chosen


def _serialize_task_public(task: Task) -> dict[str, Any]:
    return {
        "id": task.id,
        "topic_id": task.topic_id,
        "subject": task.subject,
        "exam_type": task.exam_type,
        "kim_number": task.kim_number,
        "difficulty": task.difficulty,
        "statement_md": task.statement_md,
        "hints_count": len(task.hints or []),
        "source": task.source,
    }


def _serialize_task_admin(task: Task) -> dict[str, Any]:
    data = _serialize_task_public(task)
    data.update({
        "answer": task.answer,
        "solution_md": task.solution_md,
        "hints": task.hints or [],
        "license": task.license,
        "is_active": task.is_active,
        "created_at": task.created_at.isoformat(),
    })
    return data


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class LeadIn(BaseModel):
    kind: Literal["lead", "support", "parent_report"] = "lead"
    name: str | None = None
    email: str = Field(min_length=3, max_length=255)
    contact: str | None = None
    topic: str | None = None
    message: str | None = None
    meta: dict[str, Any] | None = None


class EventIn(BaseModel):
    event: str = Field(min_length=1, max_length=80)
    path: str | None = None
    meta: dict[str, Any] | None = None


class SiteAssistantIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    email: str | None = None


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)
    role: Literal["student", "parent"] = "student"
    grade: int | None = 11
    exam_type: Literal["ege", "oge"] = "ege"
    subjects: list[str] | None = None
    target_score: int | None = 80
    consent_pdn: bool = False
    consent_parent: bool = False
    referral_code: str | None = None
    diag: dict[str, Any] | None = None


class LoginIn(BaseModel):
    email: str
    password: str


class DemoLoginIn(BaseModel):
    role: Literal["student", "parent", "admin"]


class ProfilePatchIn(BaseModel):
    name: str | None = None
    grade: int | None = None
    exam_type: Literal["ege", "oge"] | None = None
    subjects: list[str] | None = None
    target_score: int | None = None
    exam_date: str | None = None
    consent_parent: bool | None = None


class HintIn(BaseModel):
    step: int = Field(ge=1, le=3)


class AttemptIn(BaseModel):
    answer: str = Field(default="")
    used_hints: int | bool = 0


class TestAnswerItem(BaseModel):
    task_id: int
    answer: str = ""


class TestSubmitIn(BaseModel):
    answers: list[TestAnswerItem]


class MockExamStartIn(BaseModel):
    subject: Literal["math", "inf"]
    exam_type: Literal["ege", "oge"]
    mode: Literal["quick", "full"] = "quick"


class MockExamSubmitIn(BaseModel):
    answers: list[TestAnswerItem]
    elapsed_sec: int | None = None


class TutorChatIn(BaseModel):
    subject: Literal["math", "inf"]
    message: str = Field(min_length=1, max_length=2000)
    topic_id: str | None = None
    task_id: int | None = None
    lecture_segment_id: str | None = None


class OrderCreateIn(BaseModel):
    tariff_code: str
    use_bonus_points: int = 0
    promo_code: str | None = None
    payment_method: Literal["sbp", "card"] = "sbp"
    beneficiary_id: int | None = None


class ParentLinkIn(BaseModel):
    invite_code: str = Field(min_length=3, max_length=40)


class AdminGenerateIn(BaseModel):
    subject: Literal["math", "inf"]
    count_per_topic: int = Field(default=3, ge=1, le=30)


class AdminTaskCreateIn(BaseModel):
    topic_id: str
    kim_number: str = "1"
    difficulty: int = Field(default=1, ge=1, le=3)
    statement_md: str
    answer: str
    solution_md: str
    hints: list[str] = Field(default_factory=list)
    source: str = "methodist"
    license: str = "own"
    is_active: bool = True


class AdminTaskPatchIn(BaseModel):
    is_active: bool | None = None
    source: str | None = None


# ---------------------------------------------------------------------------
# 1. Health, Leads, Events, Site Assistant
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "bez-shpor-api", "db": "ok"}


@app.post("/api/leads")
def create_lead(payload: LeadIn, db: Session = Depends(get_db)):
    check_rate_limit(f"leads:{(payload.email or 'anon').strip().lower()}", 10, 60)
    lead = Lead(
        ticket_number=_new_ticket_number(),
        kind=payload.kind,
        name=payload.name,
        email=payload.email.strip().lower(),
        contact=payload.contact,
        topic=payload.topic,
        message=payload.message,
        meta=payload.meta,
        status="new",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"id": lead.id, "ticket_number": lead.ticket_number, "status": "ok"}


@app.post("/api/events")
def track_event(
    payload: EventIn,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    ev = AnalyticsEvent(
        user_id=user.id if user else None,
        event=payload.event,
        path=payload.path,
        meta=payload.meta,
    )
    db.add(ev)
    db.commit()
    return {"ok": True}


@app.post("/api/site-assistant")
def site_assistant(payload: SiteAssistantIn, db: Session = Depends(get_db)):
    ans = answer_site_assistant(payload.message)
    resp: dict[str, Any] = {
        "reply": ans["reply"],
        "suggestions": ans["suggestions"],
    }
    if ans.get("needs_ticket"):
        lead = Lead(
            ticket_number=_new_ticket_number(),
            kind="support",
            name=None,
            email=(payload.email or "unknown@bezshpor.local").strip().lower(),
            topic="site_assistant_escalation",
            message=payload.message,
            status="new",
        )
        db.add(lead)
        db.commit()
        db.refresh(lead)
        resp["ticket_number"] = lead.ticket_number
    return resp


# ---------------------------------------------------------------------------
# 2. Auth & Profile
# ---------------------------------------------------------------------------

@app.post("/api/auth/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    if not payload.consent_pdn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Необходимо согласие на обработку персональных данных (152-ФЗ).",
        )
    email_norm = payload.email.strip().lower()
    check_rate_limit(f"auth_reg:{email_norm}", 10, 60)
    if db.scalar(select(User).where(User.email == email_norm)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован.",
        )

    referred_by_id: int | None = None
    if payload.referral_code:
        ref_code = payload.referral_code.strip().upper()
        referrer = db.scalar(select(User).where(User.referral_code == ref_code))
        if referrer and referrer.email != email_norm:
            referred_by_id = referrer.id

    user = User(
        name=payload.name.strip(),
        email=email_norm,
        password_hash=hash_password(payload.password),
        role=payload.role,
        grade=payload.grade if payload.role == "student" else None,
        exam_type=payload.exam_type,
        subjects=payload.subjects or ["math", "inf"],
        target_score=payload.target_score,
        exam_date=date.today() + timedelta(days=150) if payload.role == "student" else None,
        consent_pdn=True,
        consent_parent=payload.consent_parent,
        referral_code=_unique_code(db, User.referral_code, "BS"),
        referred_by_id=referred_by_id,
        invite_code=_unique_code(db, User.invite_code, "INV"),
        bonus_points=0,
        streak_days=1,
        last_active_date=date.today(),
        diag=payload.diag,
    )
    db.add(user)
    db.flush()

    _add_bonus(db, user, 50, "register", "Приветственный бонус за регистрацию")
    _unlock_achievement(db, user.id, "welcome")
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role)
    return {"token": token, "user": _serialize_user(user)}


@app.post("/api/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    check_rate_limit(f"auth_login:{email_norm}", 15, 60)
    user = db.scalar(select(User).where(User.email == email_norm))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль.",
        )
    _touch_streak(user)
    db.commit()
    token = create_access_token(user.id, user.role)
    return {"token": token, "user": _serialize_user(user)}


@app.post("/api/auth/demo-login")
def demo_login(payload: DemoLoginIn, db: Session = Depends(get_db)):
    if not settings.ENABLE_DEMO_LOGIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Демо-вход отключён.",
        )
    email_map = {
        "student": "student@demo.bezshpor.ru",
        "parent": "parent@demo.bezshpor.ru",
        "admin": "admin@demo.bezshpor.ru",
    }
    user = db.scalar(select(User).where(User.email == email_map[payload.role]))
    if not user:
        seed_database(db)
        user = db.scalar(select(User).where(User.email == email_map[payload.role]))
    if not user:
        raise HTTPException(status_code=404, detail="Демо-аккаунт не найден.")
    token = create_access_token(user.id, user.role)
    return {"token": token, "user": _serialize_user(user)}


@app.get("/api/auth/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = _get_active_subscription(db, user.id)
    return {
        "user": _serialize_user(user),
        "subscription": _serialize_subscription(sub),
        "quota": _get_quota(db, user),
    }


@app.patch("/api/profile")
def update_profile(
    payload: ProfilePatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None and payload.name.strip():
        user.name = payload.name.strip()
    if payload.grade is not None:
        user.grade = payload.grade
    if payload.exam_type is not None:
        user.exam_type = payload.exam_type
    if payload.subjects is not None:
        user.subjects = payload.subjects
    if payload.target_score is not None:
        user.target_score = payload.target_score
    if payload.exam_date is not None:
        try:
            new_date = date.fromisoformat(payload.exam_date) if payload.exam_date else None
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Некорректный формат exam_date (ожидается YYYY-MM-DD).") from exc
        if new_date is not None and user.role != "admin":
            days_left = (new_date - date.today()).days
            prev_far = (user.exam_date is None) or ((user.exam_date - date.today()).days > 14)
            if days_left <= 3 and prev_far:
                raise HTTPException(
                    status_code=400,
                    detail="Без шпор! Нельзя перенести дату экзамена на ближайшие 3 дня ради досрочного открытия памятки.",
                )
        user.exam_date = new_date
    if payload.consent_parent is not None:
        user.consent_parent = payload.consent_parent
    db.commit()
    db.refresh(user)
    return {"user": _serialize_user(user)}


# ---------------------------------------------------------------------------
# 3. Dashboard, Topics, Lectures, Tasks, Tests
# ---------------------------------------------------------------------------

@app.get("/api/dashboard")
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    summary = _build_student_summary(db, user)
    now = utcnow()
    reviews = list(
        db.scalars(
            select(SpacedReview)
            .where(SpacedReview.user_id == user.id)
            .order_by(SpacedReview.next_review_at)
        )
    )
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    spaced_list = [
        {
            "topic_id": r.topic_id,
            "title": topic_map[r.topic_id].title if r.topic_id in topic_map else r.topic_id,
            "subject": topic_map[r.topic_id].subject if r.topic_id in topic_map else "math",
            "interval_days": r.interval_days,
            "stage": r.stage,
            "last_score_pct": r.last_score_pct,
            "next_review_at": r.next_review_at.isoformat(),
            "due_now": r.next_review_at <= now,
        }
        for r in reviews
    ]

    # Build actionable today plan (diagnostic weak topics first, then current exam_type)
    diag = user.diag if isinstance(user.diag, dict) else None
    diag_weak = set(diag.get("weak_topics") or []) if diag else set()
    user_exam = (user.exam_type or "ege").lower()

    def _plan_sort_key(tp: dict[str, Any]) -> tuple[int, int, str]:
        tid = tp["topic_id"]
        in_weak = 0 if tid in diag_weak else 1
        exam_match = 0 if (tp.get("exam_type") or "").lower() == user_exam else 1
        return (in_weak, exam_match, tid)

    today_plan: list[dict[str, Any]] = []
    for r in spaced_list:
        if r["due_now"]:
            today_plan.append({
                "kind": "review",
                "topic_id": r["topic_id"],
                "title": f"Повторить тему «{r['title']}»",
                "subtitle": f"Интервал {r['interval_days']} дн. • прошлый результат {r['last_score_pct']}%",
                "minutes": 10,
                "priority": r["topic_id"] in diag_weak,
            })
    for tp in sorted(summary["topics_progress"], key=_plan_sort_key):
        is_prio = tp["topic_id"] in diag_weak
        prio_prefix = "Приоритет по диагностике • " if is_prio else ""
        if not tp["lecture_completed"]:
            today_plan.append({
                "kind": "lecture",
                "topic_id": tp["topic_id"],
                "title": f"Лекция: {tp['title']}",
                "subtitle": f"{prio_prefix}{'Кот Пифагор' if tp['subject'] == 'math' else 'Бобёр Байт'} • +{25} бонусов",
                "minutes": tp["estimated_minutes"],
                "priority": is_prio,
            })
        elif not tp["test_passed"]:
            today_plan.append({
                "kind": "test",
                "topic_id": tp["topic_id"],
                "title": f"Контрольная (9 задач): {tp['title']}",
                "subtitle": f"{prio_prefix}Порог зачёта 70% • +40 бонусов за первый зачёт",
                "minutes": 20,
                "priority": is_prio,
            })

    return {
        "stats": {
            "solved_total": summary["solved_total"],
            "accuracy_pct": summary["accuracy_pct"],
            "tests_passed": summary["tests_passed"],
            "mock_exams_count": summary["mock_exams_count"],
            "streak_days": summary["streak_days"],
            "bonus_points": summary["bonus_points"],
            "predicted_scores": summary["predicted_scores"],
        },
        "today_plan": today_plan[:6],
        "spaced_reviews": spaced_list,
        "topics_progress": summary["topics_progress"],
        "diagnostic": diag,
    }


@app.get("/api/topics")
def list_topics(
    subject: str | None = None,
    exam_type: str | None = None,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    stmt = select(Topic).order_by(Topic.subject, Topic.order_index)
    if subject:
        stmt = stmt.where(Topic.subject == subject)
    if exam_type:
        stmt = stmt.where(Topic.exam_type == exam_type)
    topics = list(db.scalars(stmt))
    if user:
        return [_compute_topic_progress(db, user.id, t) for t in topics]
    return [
        {
            "topic_id": t.id,
            "subject": t.subject,
            "exam_type": t.exam_type,
            "title": t.title,
            "description": t.description,
            "kim_number": t.kim_number,
            "mascot": t.mascot,
            "is_free_trial": t.is_free_trial,
            "estimated_minutes": t.estimated_minutes,
            "lecture_completed": False,
            "solved_tasks": 0,
            "attempts_total": 0,
            "accuracy_pct": 0,
            "best_test_score_pct": None,
            "test_passed": False,
            "progress_pct": 0,
            "next_review_at": None,
            "review_interval_days": None,
        }
        for t in topics
    ]


@app.get("/api/topics/{topic_id}")
def get_topic_detail(topic_id: str, db: Session = Depends(get_db)):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    counts = {}
    for diff in (1, 2, 3):
        counts[str(diff)] = db.scalar(
            select(func.count(Task.id)).where(
                Task.topic_id == topic_id,
                Task.difficulty == diff,
                Task.is_active.is_(True),
            )
        ) or 0
    return {
        "topic": {
            "id": topic.id,
            "subject": topic.subject,
            "exam_type": topic.exam_type,
            "title": topic.title,
            "description": topic.description,
            "kim_number": topic.kim_number,
            "mascot": topic.mascot,
            "is_free_trial": topic.is_free_trial,
            "estimated_minutes": topic.estimated_minutes,
        },
        "lecture": get_lecture(topic_id),
        "task_counts": counts,
    }


@app.post("/api/topics/{topic_id}/lecture-complete")
def complete_lecture(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    existing = db.scalar(
        select(LectureCompletion).where(
            LectureCompletion.user_id == user.id,
            LectureCompletion.topic_id == topic_id,
        )
    )
    bonus_awarded = 0
    if not existing:
        db.add(LectureCompletion(user_id=user.id, topic_id=topic_id))
        bonus_awarded = 25
        _add_bonus(db, user, bonus_awarded, "lecture_complete", f"Лекция: {topic.title}")
        _unlock_achievement(db, user.id, "first_lecture")
        _touch_streak(user)
        db.commit()
        db.refresh(user)
    return {
        "ok": True,
        "bonus_awarded": bonus_awarded,
        "bonus_points": user.bonus_points,
    }


@app.get("/api/tasks")
def list_tasks(
    subject: str | None = None,
    exam_type: str | None = None,
    topic_id: str | None = None,
    difficulty: int | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(Task).where(Task.is_active.is_(True))
    if subject:
        stmt = stmt.where(Task.subject == subject)
    if exam_type:
        stmt = stmt.where(Task.exam_type == exam_type)
    if topic_id:
        stmt = stmt.where(Task.topic_id == topic_id)
    if difficulty is not None:
        stmt = stmt.where(Task.difficulty == difficulty)
    stmt = stmt.order_by(Task.difficulty, Task.id).limit(limit)
    tasks = list(db.scalars(stmt))
    return [_serialize_task_public(t) for t in tasks]


@app.post("/api/tasks/{task_id}/hint")
def get_task_hint(
    task_id: int,
    payload: HintIn,
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task or not task.is_active:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    hints = task.hints or []
    if not hints:
        raise HTTPException(status_code=404, detail="Для этой задачи нет подсказок.")
    idx = min(payload.step, len(hints)) - 1
    return {
        "step": idx + 1,
        "hint": hints[idx],
        "total_hints": len(hints),
    }


@app.post("/api/tasks/{task_id}/attempt")
def submit_attempt(
    task_id: int,
    payload: AttemptIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task or not task.is_active:
        raise HTTPException(status_code=404, detail="Задача не найдена.")

    used_hints_int = int(payload.used_hints) if not isinstance(payload.used_hints, bool) else (1 if payload.used_hints else 0)
    is_correct = _answers_match(payload.answer, task.answer)

    already_solved = db.scalar(
        select(Attempt.id).where(
            Attempt.user_id == user.id,
            Attempt.task_id == task.id,
            Attempt.correct.is_(True),
        )
    ) is not None

    db.add(
        Attempt(
            user_id=user.id,
            task_id=task.id,
            topic_id=task.topic_id,
            user_answer=payload.answer.strip(),
            correct=is_correct,
            used_hints=used_hints_int,
        )
    )
    _touch_streak(user)

    bonus_awarded = 0
    if is_correct:
        if not already_solved:
            bonus_awarded = 5 if used_hints_int == 0 else 2
            _add_bonus(
                db,
                user,
                bonus_awarded,
                "task_solve",
                f"Верное решение задачи #{task.id}" + (" (без подсказок)" if used_hints_int == 0 else " (с подсказкой)"),
            )
        _unlock_achievement(db, user.id, "first_solve")
        no_hints_solved = db.scalar(
            select(func.count(func.distinct(Attempt.task_id))).where(
                Attempt.user_id == user.id,
                Attempt.correct.is_(True),
                Attempt.used_hints == 0,
            )
        ) or 0
        # Account for the current unflushed attempt
        if not already_solved and used_hints_int == 0:
            no_hints_solved += 1
        if no_hints_solved >= 5:
            _unlock_achievement(db, user.id, "no_hints_5")

    db.commit()
    db.refresh(user)

    if task.subject == "math":
        comment = (
            "Мяу, чистое попадание! Знаки на месте, ОДЗ в порядке — так держать!"
            if is_correct
            else "Почти! Перепроверь знаки и посмотри разбор ниже — в следующий раз заберёшь этот балл."
        )
    else:
        comment = (
            "Блестяще! Алгоритм крепче плотины — ответ полностью сошёлся."
            if is_correct
            else "Спокойно! Проверь границы range() и остатки в разборе — и погнали дальше."
        )

    return {
        "correct": is_correct,
        "expected_answer": task.answer,
        "solution_md": task.solution_md,
        "mascot_comment": comment,
        "bonus_awarded": bonus_awarded,
        "bonus_points": user.bonus_points,
    }


@app.get("/api/topics/{topic_id}/test")
def get_topic_test(topic_id: str, db: Session = Depends(get_db)):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    tasks = _ensure_test_tasks(db, topic_id)
    return {
        "topic_id": topic_id,
        "title": topic.title,
        "threshold_pct": 70,
        "total": len(tasks),
        "tasks": [_serialize_task_public(t) for t in tasks],
    }


@app.post("/api/topics/{topic_id}/test/submit")
def submit_topic_test(
    topic_id: str,
    payload: TestSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")

    seen_ids: set[int] = set()
    items: list[dict[str, Any]] = []
    correct_count = 0
    for ans in payload.answers:
        if ans.task_id in seen_ids or len(seen_ids) >= 9:
            continue
        seen_ids.add(ans.task_id)
        task = db.get(Task, ans.task_id)
        if not task or task.topic_id != topic_id:
            continue
        ok = _answers_match(ans.answer, task.answer)
        if ok:
            correct_count += 1
        items.append({
            "task_id": task.id,
            "difficulty": task.difficulty,
            "statement_md": task.statement_md,
            "user_answer": ans.answer.strip(),
            "expected_answer": task.answer,
            "correct": ok,
            "solution_md": task.solution_md,
        })
        db.add(
            Attempt(
                user_id=user.id,
                task_id=task.id,
                topic_id=topic_id,
                user_answer=ans.answer.strip(),
                correct=ok,
                used_hints=0,
            )
        )

    total = 9
    score_pct = round(correct_count / total * 100)
    passed = score_pct >= 70

    already_passed = db.scalar(
        select(TestSubmission.id).where(
            TestSubmission.user_id == user.id,
            TestSubmission.topic_id == topic_id,
            TestSubmission.passed.is_(True),
        )
    ) is not None

    bonus_awarded = 0
    if passed and not already_passed:
        bonus_awarded = 40
        _add_bonus(db, user, bonus_awarded, "test_passed", f"Контрольная сдана: {topic.title}")
        _unlock_achievement(db, user.id, "test_passed")

    # Spaced repetition update: [1, 3, 7, 14, 30]
    review = db.scalar(
        select(SpacedReview).where(
            SpacedReview.user_id == user.id,
            SpacedReview.topic_id == topic_id,
        )
    )
    now = utcnow()
    if passed:
        new_stage = min(len(REVIEW_INTERVALS) - 1, (review.stage + 1) if review else 0)
    else:
        new_stage = 0
    next_days = REVIEW_INTERVALS[new_stage]
    if not review:
        review = SpacedReview(
            user_id=user.id,
            topic_id=topic_id,
            stage=new_stage,
            interval_days=next_days,
            next_review_at=now + timedelta(days=next_days),
            last_score_pct=score_pct,
            updated_at=now,
        )
        db.add(review)
    else:
        review.stage = new_stage
        review.interval_days = next_days
        review.next_review_at = now + timedelta(days=next_days)
        review.last_score_pct = score_pct
        review.updated_at = now

    db.add(
        TestSubmission(
            user_id=user.id,
            topic_id=topic_id,
            correct_count=correct_count,
            total=total,
            score_pct=score_pct,
            passed=passed,
            details=items,
        )
    )
    _touch_streak(user)
    if passed:
        _notify_linked_parents(
            db,
            user,
            "test_passed",
            f"Зачтена контрольная: {user.name}",
            f"Тема «{topic.title}» сдана на {score_pct}% ({correct_count}/{total}).",
        )
    db.commit()

    if topic.subject == "math":
        mascot_summary = (
            f"Мяу, блестяще! {correct_count} из {total} ({score_pct}%) — тема зачтена. Повторим через {next_days} дн.!"
            if passed
            else f"{correct_count} из {total} ({score_pct}%). До зачёта чуть-чуть не хватило — разбери ошибки ниже и вернёмся завтра!"
        )
    else:
        mascot_summary = (
            f"Плотина выдержала! {correct_count} из {total} ({score_pct}%) — зачёт! Следующее повторение через {next_days} дн."
            if passed
            else f"{correct_count} из {total} ({score_pct}%). Не беда — изучи разборы ниже, подкрутим слабые шаги и пересдадим!"
        )

    return {
        "correct_count": correct_count,
        "total": total,
        "score_pct": score_pct,
        "threshold_pct": 70,
        "passed": passed,
        "next_review_days": next_days,
        "bonus_awarded": bonus_awarded,
        "mascot_summary": mascot_summary,
        "items": items,
    }


# ---------------------------------------------------------------------------
# 3b. Mock Exams (Пробники с таймером и баллами)
# ---------------------------------------------------------------------------

EGE_MATH_SCALE_10: dict[int, int] = {
    0: 0, 1: 11, 2: 22, 3: 33, 4: 45, 5: 58, 6: 68, 7: 76, 8: 84, 9: 92, 10: 100,
}
EGE_INF_SCALE_10: dict[int, int] = {
    0: 0, 1: 10, 2: 20, 3: 30, 4: 42, 5: 55, 6: 66, 7: 75, 8: 84, 9: 92, 10: 100,
}


def _score_mock_exam(subject: str, exam_type: str, correct_count: int, total: int) -> tuple[int, int | None]:
    if exam_type == "ege":
        scale = EGE_MATH_SCALE_10 if subject == "math" else EGE_INF_SCALE_10
        key = max(0, min(10, round(correct_count * 10 / max(total, 1))))
        return scale[key], None
    pct = round(correct_count / max(total, 1) * 100)
    if correct_count >= 8:
        grade = 5
    elif correct_count >= 6:
        grade = 4
    elif correct_count >= 4:
        grade = 3
    else:
        grade = 2
    return pct, grade


def _assemble_mock_exam_tasks(
    db: Session,
    subject: str,
    exam_type: str,
    mode: str = "quick",
) -> tuple[list[Task], dict[str, Topic]]:
    topics = list(
        db.scalars(
            select(Topic)
            .where(Topic.subject == subject, Topic.exam_type == exam_type)
            .order_by(Topic.order_index)
        )
    )
    if not topics:
        raise HTTPException(status_code=404, detail="Темы для выбранного трека не найдены.")
    topic_map = {t.id: t for t in topics}
    chosen: list[Task] = []
    chosen_ids: set[int] = set()

    plan_counts = ((1, 6), (2, 7), (3, 5)) if mode == "full" else ((1, 4), (2, 4), (3, 2))
    for diff, needed in plan_counts:
        buckets: dict[str, list[Task]] = {}
        for t in topics:
            rows = list(
                db.scalars(
                    select(Task)
                    .where(
                        Task.topic_id == t.id,
                        Task.difficulty == diff,
                        Task.is_active.is_(True),
                    )
                    .order_by(Task.id)
                )
            )
            buckets[t.id] = [r for r in rows if r.id not in chosen_ids]

        picked_for_diff = 0
        topic_idx = 0
        safety = 0
        while picked_for_diff < needed and safety < 60:
            safety += 1
            topic = topics[topic_idx % len(topics)]
            topic_idx += 1
            pool = buckets[topic.id]
            if pool:
                task = pool.pop(0)
                if task.id in chosen_ids:
                    continue
                chosen.append(task)
                chosen_ids.add(task.id)
                picked_for_diff += 1
            elif safety >= len(topics):
                new_data = generate_task(topic.id, diff)
                new_task = Task(**new_data)
                db.add(new_task)
                db.flush()
                chosen.append(new_task)
                chosen_ids.add(new_task.id)
                picked_for_diff += 1

    return chosen, topic_map


def _build_mock_exam_mascot_summary(
    subject: str,
    exam_type: str,
    correct_count: int,
    total: int,
    scaled_score: int,
    grade_oge: int | None,
    weak_topics: list[dict[str, str]],
) -> str:
    weak_note = (
        f" Подтянем темы: {', '.join(w['title'] for w in weak_topics[:3])} — уже добавил их в план повторений!"
        if weak_topics
        else " Ошибок нет — отличная форма!"
    )
    if exam_type == "ege":
        score_text = f"прогноз {scaled_score} из 100 баллов ЕГЭ"
    else:
        score_text = f"оценка «{grade_oge}» ({scaled_score}%)"
    if subject == "math":
        return f"Мяу, пробник сдан: {correct_count} из {total} — {score_text}.{weak_note}"
    return f"Бобёр Байт проверил пробник: {correct_count} из {total} — {score_text}.{weak_note}"


@app.post("/api/exams/start")
def start_mock_exam(
    payload: MockExamStartIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tasks, topic_map = _assemble_mock_exam_tasks(db, payload.subject, payload.exam_type, mode=payload.mode)
    now = utcnow()
    time_limit = 5400 if payload.mode == "full" else 1800
    exam = MockExam(
        user_id=user.id,
        subject=payload.subject,
        exam_type=payload.exam_type,
        status="in_progress",
        task_ids=[t.id for t in tasks],
        time_limit_sec=time_limit,
        total=len(tasks),
        started_at=now,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)

    return {
        "exam_id": exam.id,
        "subject": exam.subject,
        "exam_type": exam.exam_type,
        "time_limit_sec": exam.time_limit_sec,
        "started_at": exam.started_at.isoformat(),
        "tasks": [
            {
                "id": t.id,
                "topic_id": t.topic_id,
                "topic_title": topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id,
                "kim_number": t.kim_number,
                "difficulty": t.difficulty,
                "statement_md": t.statement_md,
            }
            for t in tasks
        ],
    }


@app.post("/api/exams/{exam_id}/submit")
def submit_mock_exam(
    exam_id: int,
    payload: MockExamSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = db.get(MockExam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Пробный экзамен не найден.")
    if exam.user_id != user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к этому пробному экзамену.")

    topic_map = {t.id: t for t in db.scalars(select(Topic))}

    if exam.status == "finished":
        weak_topics = [
            {"topic_id": tid, "title": topic_map[tid].title if tid in topic_map else tid}
            for tid in (exam.weak_topic_ids or [])
        ]
        elapsed = (
            int((exam.finished_at - exam.started_at).total_seconds())
            if exam.finished_at and exam.started_at
            else 0
        )
        return {
            "exam_id": exam.id,
            "subject": exam.subject,
            "exam_type": exam.exam_type,
            "correct_count": exam.correct_count,
            "total": exam.total,
            "primary_score": exam.primary_score,
            "scaled_score": exam.scaled_score,
            "grade_oge": exam.grade_oge,
            "elapsed_sec": max(0, elapsed),
            "weak_topics": weak_topics,
            "bonus_awarded": 0,
            "mascot_summary": _build_mock_exam_mascot_summary(
                exam.subject, exam.exam_type, exam.correct_count, exam.total,
                exam.scaled_score, exam.grade_oge, weak_topics,
            ),
            "items": exam.details or [],
        }

    answer_map = {a.task_id: (a.answer or "").strip() for a in payload.answers}
    items: list[dict[str, Any]] = []
    correct_count = 0
    weak_topic_ids: list[str] = []
    weak_seen: set[str] = set()
    now = utcnow()

    for tid in (exam.task_ids or []):
        task = db.get(Task, tid)
        if not task:
            continue
        user_ans = answer_map.get(tid, "")
        ok = _answers_match(user_ans, task.answer)
        if ok:
            correct_count += 1
        elif task.topic_id not in weak_seen:
            weak_seen.add(task.topic_id)
            weak_topic_ids.append(task.topic_id)

        topic_title = topic_map[task.topic_id].title if task.topic_id in topic_map else task.topic_id
        items.append({
            "task_id": task.id,
            "topic_title": topic_title,
            "kim_number": task.kim_number,
            "difficulty": task.difficulty,
            "statement_md": task.statement_md,
            "user_answer": user_ans,
            "expected_answer": task.answer,
            "correct": ok,
            "solution_md": task.solution_md,
        })
        db.add(
            Attempt(
                user_id=user.id,
                task_id=task.id,
                topic_id=task.topic_id,
                user_answer=user_ans,
                correct=ok,
                used_hints=0,
            )
        )

    total = len(exam.task_ids or []) or 10
    primary_score = correct_count
    scaled_score, grade_oge = _score_mock_exam(exam.subject, exam.exam_type, correct_count, total)

    # Put weak topics into SpacedReview if missing
    for w_tid in weak_topic_ids:
        existing_review = db.scalar(
            select(SpacedReview).where(
                SpacedReview.user_id == user.id,
                SpacedReview.topic_id == w_tid,
            )
        )
        if not existing_review:
            db.add(
                SpacedReview(
                    user_id=user.id,
                    topic_id=w_tid,
                    stage=0,
                    interval_days=1,
                    next_review_at=now + timedelta(days=1),
                    last_score_pct=round(correct_count / total * 100),
                    updated_at=now,
                )
            )

    # Award +60 bonus once per completed exam and unlock first_mock_exam
    bonus_awarded = 60
    _add_bonus(
        db,
        user,
        bonus_awarded,
        "mock_exam_finish",
        f"Пробный экзамен ({exam.exam_type.upper()} {exam.subject}): {correct_count}/{total}",
    )
    _unlock_achievement(db, user.id, "first_mock_exam")
    _touch_streak(user)

    elapsed_sec = (
        max(0, min(exam.time_limit_sec * 4, int(payload.elapsed_sec)))
        if payload.elapsed_sec is not None
        else max(0, int((now - exam.started_at).total_seconds()))
    )

    exam.status = "finished"
    exam.correct_count = correct_count
    exam.total = total
    exam.primary_score = primary_score
    exam.scaled_score = scaled_score
    exam.grade_oge = grade_oge
    exam.weak_topic_ids = weak_topic_ids
    exam.details = items
    exam.finished_at = now

    subj_label = "Математика" if exam.subject == "math" else "Информатика"
    score_desc = (
        f"{scaled_score}/100"
        if exam.exam_type == "ege"
        else f"оценка {grade_oge} ({primary_score}/{total})"
    )
    _create_notification(
        db,
        user.id,
        "mock_exam",
        f"Пробник сдан: {exam.exam_type.upper()} · {subj_label}",
        f"Результат: {score_desc}, верных {correct_count}/{total}. Начислено +{bonus_awarded} бонусов.",
        action_tab="exams",
    )
    _notify_linked_parents(
        db,
        user,
        "mock_exam",
        f"Сдан пробник: {user.name}",
        f"{exam.exam_type.upper()} · {subj_label}: {score_desc} (верных {correct_count}/{total}).",
    )
    db.commit()
    db.refresh(exam)

    weak_topics = [
        {"topic_id": w_tid, "title": topic_map[w_tid].title if w_tid in topic_map else w_tid}
        for w_tid in weak_topic_ids
    ]

    return {
        "exam_id": exam.id,
        "subject": exam.subject,
        "exam_type": exam.exam_type,
        "correct_count": correct_count,
        "total": total,
        "primary_score": primary_score,
        "scaled_score": scaled_score,
        "grade_oge": grade_oge,
        "elapsed_sec": elapsed_sec,
        "weak_topics": weak_topics,
        "bonus_awarded": bonus_awarded,
        "mascot_summary": _build_mock_exam_mascot_summary(
            exam.subject, exam.exam_type, correct_count, total, scaled_score, grade_oge, weak_topics,
        ),
        "items": items,
    }


@app.get("/api/exams/history")
def list_mock_exam_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    exams = list(
        db.scalars(
            select(MockExam)
            .where(MockExam.user_id == user.id, MockExam.status == "finished")
            .order_by(desc(MockExam.finished_at), desc(MockExam.id))
        )
    )
    return [
        {
            "exam_id": e.id,
            "subject": e.subject,
            "exam_type": e.exam_type,
            "correct_count": e.correct_count,
            "total": e.total,
            "primary_score": e.primary_score,
            "scaled_score": e.scaled_score,
            "grade_oge": e.grade_oge,
            "weak_topics": [
                {"topic_id": w_tid, "title": topic_map[w_tid].title if w_tid in topic_map else w_tid}
                for w_tid in (e.weak_topic_ids or [])
            ],
            "finished_at": e.finished_at.isoformat() if e.finished_at else None,
        }
        for e in exams
    ]


# ---------------------------------------------------------------------------
# 4. Tutor Chat
# ---------------------------------------------------------------------------

@app.get("/api/tutor/history")
def tutor_history(
    subject: Literal["math", "inf"] = Query(default="math"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    meta = MASCOT_META[subject]
    msgs = list(
        db.scalars(
            select(TutorMessage)
            .where(TutorMessage.user_id == user.id, TutorMessage.subject == subject)
            .order_by(TutorMessage.id)
            .limit(100)
        )
    )
    return {
        "mascot": meta["mascot"],
        "mascot_name": meta["mascot_name"],
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "mascot": m.mascot,
                "content": m.content,
                "topic_id": m.topic_id,
                "task_id": m.task_id,
                "lecture_segment_id": m.lecture_segment_id,
                "cache_hit": m.cache_hit,
                "blocked_cheatsheet": m.blocked_cheatsheet,
                "lite_mode": m.lite_mode,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }


@app.post("/api/tutor/chat")
def tutor_chat(
    payload: TutorChatIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit(f"tutor_chat:{user.id}", 30, 60)
    sub = _get_active_subscription(db, user.id)
    quota = _get_quota(db, user)
    lite_mode = quota["messages_used"] >= quota["messages_limit"]

    task_statement: str | None = None
    if payload.task_id:
        task = db.get(Task, payload.task_id)
        if task:
            task_statement = task.statement_md

    meta = MASCOT_META[payload.subject]
    # Save user message
    db.add(
        TutorMessage(
            user_id=user.id,
            subject=payload.subject,
            role="user",
            mascot=meta["mascot"],
            content=payload.message.strip(),
            topic_id=payload.topic_id,
            task_id=payload.task_id,
            lecture_segment_id=payload.lecture_segment_id,
        )
    )

    result = ask_mascot(
        subject=payload.subject,
        message=payload.message,
        topic_id=payload.topic_id,
        task_statement=task_statement,
        lecture_segment_id=payload.lecture_segment_id,
        lite_mode=lite_mode,
    )

    # Save assistant message
    db.add(
        TutorMessage(
            user_id=user.id,
            subject=payload.subject,
            role="assistant",
            mascot=result["mascot"],
            content=result["reply"],
            topic_id=payload.topic_id,
            task_id=payload.task_id,
            lecture_segment_id=payload.lecture_segment_id,
            cache_hit=result["cache_hit"],
            blocked_cheatsheet=result["blocked_cheatsheet"],
            lite_mode=result["lite_mode"],
        )
    )

    # Consume Fair Use quota only if not a Level-0 FAQ cache hit and not a blocked cheatsheet
    if sub and not result["cache_hit"] and not result["blocked_cheatsheet"]:
        sub.messages_used += 1

    _touch_streak(user)
    db.commit()

    updated_quota = _get_quota(db, user)
    return {
        "mascot": result["mascot"],
        "mascot_name": result["mascot_name"],
        "reply": result["reply"],
        "cache_hit": result["cache_hit"],
        "blocked_cheatsheet": result["blocked_cheatsheet"],
        "lite_mode": result["lite_mode"],
        "quota": updated_quota,
    }


class Part2CheckIn(BaseModel):
    subject: Literal["math", "inf"] = "math"
    kim_number: str = Field(default="13", max_length=16)
    statement: str = Field(default="", max_length=2000)
    solution: str = Field(default="", max_length=4000)
    image_base64: str | None = Field(default=None, max_length=7_500_000)
    max_points: int = Field(default=2, ge=1, le=4)


@app.post("/api/tutor/check-part2")
def tutor_check_part2(
    payload: Part2CheckIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit(f"part2:{user.id}", 15, 60)
    sub = _get_active_subscription(db, user.id)
    free_demo = False
    if sub:
        if sub.part2_limit > 0 and sub.part2_used >= sub.part2_limit:
            raise HTTPException(
                status_code=429,
                detail="Лимит проверок 2-й части по тарифу исчерпан. Подключите Бустер (+30 проверок).",
            )
    else:
        demo_used = db.scalar(
            select(func.count(AnalyticsEvent.id)).where(
                AnalyticsEvent.user_id == user.id,
                AnalyticsEvent.event == "part2_demo_check",
            )
        ) or 0
        if demo_used >= 3:
            raise HTTPException(
                status_code=429,
                detail="Бесплатные 3 демо-проверки 2-й части использованы. Оформите подписку для продолжения.",
            )
        free_demo = True

    combined_sol = (payload.solution or "").strip()
    ocr_provider: str | None = None
    ocr_note: str | None = None
    if payload.image_base64:
        ocr_text, ocr_provider = extract_text_from_image_b64(payload.image_base64)
        if ocr_text:
            combined_sol = f"{combined_sol}\n\n[Распознано с фото]:\n{ocr_text}".strip()
            ocr_note = "Текст решения успешно распознан с фото — проверь ниже и при желании дополни."
        elif ocr_provider == "ocr-too-large":
            return {
                "score": 0,
                "max_points": payload.max_points,
                "verdict": "Файл слишком большой",
                "criteria_md": "Фото должно быть не больше 5 МБ (JPG, PNG или WEBP). Сожми снимок или вставь решение текстом.",
                "blocked_cheatsheet": False,
                "provider": "ocr-validation",
                "ocr_note": "Размер фото превышает 5 МБ.",
                "free_demo": free_demo,
                "quota": _get_quota(db, user),
            }
        elif ocr_provider in ("ocr-invalid-format", "ocr-invalid-base64"):
            return {
                "score": 0,
                "max_points": payload.max_points,
                "verdict": "Неподдерживаемый формат фото",
                "criteria_md": "Загрузи фото решения в формате JPG, PNG или WEBP, либо введи шаги текстом.",
                "blocked_cheatsheet": False,
                "provider": "ocr-validation",
                "ocr_note": "Неподдерживаемый формат изображения.",
                "free_demo": free_demo,
                "quota": _get_quota(db, user),
            }
        else:
            ocr_note = "Не удалось автоматически распознать рукописный текст с фото — перепиши или поправь ключевые шаги текстом (квота не списана)."

    if not combined_sol:
        return {
            "score": 0,
            "max_points": payload.max_points,
            "verdict": "Нужен текст или чёткое фото решения",
            "criteria_md": ocr_note or "Приложи более чёткое фото тетради или впиши свои шаги решения текстом.",
            "blocked_cheatsheet": False,
            "provider": ocr_provider or "ocr-empty",
            "ocr_note": ocr_note,
            "free_demo": free_demo,
            "quota": _get_quota(db, user),
        }

    result = check_part2_solution(
        subject=payload.subject,
        kim_number=payload.kim_number,
        statement=payload.statement,
        student_solution=combined_sol,
        max_points=payload.max_points,
    )

    if not result["blocked_cheatsheet"] and result["provider"] != "policy-filter":
        if sub:
            sub.part2_used += 1
        elif free_demo:
            db.add(
                AnalyticsEvent(
                    user_id=user.id,
                    event="part2_demo_check",
                    meta={"subject": payload.subject, "kim_number": payload.kim_number, "has_photo": bool(payload.image_base64)},
                )
            )
        _touch_streak(user)
        db.commit()

    quota = _get_quota(db, user)
    return {
        "score": result["score"],
        "max_points": result["max_points"],
        "verdict": result["verdict"],
        "criteria_md": result["criteria_md"],
        "blocked_cheatsheet": result["blocked_cheatsheet"],
        "provider": result["provider"],
        "ocr_provider": ocr_provider,
        "ocr_note": ocr_note,
        "free_demo": free_demo,
        "quota": quota,
    }


# ---------------------------------------------------------------------------
# 5. Gamification
# ---------------------------------------------------------------------------

@app.get("/api/gamification")
def get_gamification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ledger = list(
        db.scalars(
            select(BonusLedger)
            .where(BonusLedger.user_id == user.id)
            .order_by(desc(BonusLedger.id))
            .limit(50)
        )
    )
    all_ach = list(db.scalars(select(Achievement).order_by(Achievement.id)))
    unlocked_rows = {
        ua.achievement_id: ua.unlocked_at
        for ua in db.scalars(select(UserAchievement).where(UserAchievement.user_id == user.id))
    }

    invited_users = list(db.scalars(select(User).where(User.referred_by_id == user.id)))
    paid_count = sum(1 for u in invited_users if u.referral_bonus_paid)
    earned_ref_points = db.scalar(
        select(func.coalesce(func.sum(BonusLedger.amount), 0)).where(
            BonusLedger.user_id == user.id,
            BonusLedger.reason == "referral_reward",
        )
    ) or 0

    lec_done_cnt = db.scalar(select(func.count(LectureCompletion.id)).where(LectureCompletion.user_id == user.id)) or 0
    tests_pass_cnt = db.scalar(
        select(func.count(func.distinct(TestSubmission.topic_id))).where(
            TestSubmission.user_id == user.id, TestSubmission.passed.is_(True)
        )
    ) or 0
    mocks_done_cnt = db.scalar(
        select(func.count(MockExam.id)).where(MockExam.user_id == user.id, MockExam.status == "finished")
    ) or 0
    solved_cnt = db.scalar(
        select(func.count(func.distinct(Attempt.task_id))).where(Attempt.user_id == user.id, Attempt.correct.is_(True))
    ) or 0
    no_hint_cnt = db.scalar(
        select(func.count(func.distinct(Attempt.task_id))).where(
            Attempt.user_id == user.id, Attempt.correct.is_(True), Attempt.used_hints == 0
        )
    ) or 0

    def _ach_progress(code: str, unlocked: bool) -> tuple[int, int, int]:
        if unlocked:
            return 1, 1, 100
        c = code.lower()
        if "streak_7" in c or "7" in c and "streak" in c:
            cur, tgt = int(user.streak_days or 0), 7
        elif "streak" in c:
            cur, tgt = int(user.streak_days or 0), 3
        elif "mock" in c or "exam" in c:
            cur, tgt = int(mocks_done_cnt), 1
        elif "test" in c:
            cur, tgt = int(tests_pass_cnt), 1
        elif "lecture" in c:
            cur, tgt = int(lec_done_cnt), 1
        elif "hint" in c:
            cur, tgt = int(no_hint_cnt), 5
        elif "ref" in c:
            cur, tgt = int(paid_count), 1
        elif "50" in c:
            cur, tgt = int(solved_cnt), 50
        elif "10" in c or "task" in c:
            cur, tgt = int(solved_cnt), 10
        else:
            cur, tgt = 0, 1
        cur_c = min(tgt, max(0, cur))
        return cur_c, tgt, round(cur_c / max(1, tgt) * 100)

    ach_items = []
    auto_unlocked = False
    for a in all_ach:
        unlocked = a.id in unlocked_rows
        pc, pt, pp = _ach_progress(a.code, unlocked)
        if not unlocked and pc >= pt and pt > 0:
            if _unlock_achievement(db, user.id, a.code):
                unlocked = True
                unlocked_rows[a.id] = utcnow()
                pp = 100
                auto_unlocked = True
        ach_items.append({
            "code": a.code,
            "title": a.title,
            "description": a.description,
            "icon": a.icon,
            "unlocked": unlocked,
            "unlocked_at": unlocked_rows[a.id].isoformat() if unlocked else None,
            "progress_current": pc,
            "progress_target": pt,
            "progress_pct": pp,
        })
    if auto_unlocked:
        db.commit()

    return {
        "bonus_points": user.bonus_points,
        "bonus_ledger": [
            {
                "id": item.id,
                "amount": item.amount,
                "reason": item.reason,
                "description": item.description,
                "created_at": item.created_at.isoformat(),
            }
            for item in ledger
        ],
        "achievements": ach_items,
        "referral": {
            "code": user.referral_code,
            "invited_count": len(invited_users),
            "paid_count": paid_count,
            "earned_points": int(earned_ref_points),
        },
    }


# ---------------------------------------------------------------------------
# 6. Tariffs, Orders & Billing (Demo)
# ---------------------------------------------------------------------------

@app.get("/api/tariffs")
def get_tariffs():
    return TARIFFS


@app.post("/api/orders")
def create_order(
    payload: OrderCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tariff = TARIFF_MAP.get(payload.tariff_code)
    if not tariff:
        raise HTTPException(status_code=404, detail="Тариф не найден.")

    beneficiary_id = user.id
    if payload.beneficiary_id and payload.beneficiary_id != user.id:
        link = db.scalar(
            select(ParentLink).where(
                ParentLink.parent_id == user.id,
                ParentLink.child_id == payload.beneficiary_id,
            )
        )
        if not link and user.role != "admin":
            raise HTTPException(status_code=403, detail="Можно оплатить только свой аккаунт или привязанного ребёнка.")
        beneficiary_id = payload.beneficiary_id

    base_price = tariff["price_rub"]
    discount_rub = 0
    promo_norm: str | None = None
    if payload.promo_code:
        code = payload.promo_code.strip().upper()
        # Anti-self-referral guard
        beneficiary = db.get(User, beneficiary_id)
        if code == user.referral_code or (beneficiary and code == beneficiary.referral_code):
            raise HTTPException(status_code=400, detail="Нельзя использовать собственный реферальный код.")
        pct = PROMO_CODES.get(code)
        if pct:
            discount_rub = round(base_price * pct / 100)
            promo_norm = code

    max_bonus = int(base_price * 0.20)
    requested_bonus = max(0, payload.use_bonus_points)
    bonus_used = min(requested_bonus, max_bonus, user.bonus_points or 0, max(0, base_price - discount_rub))
    final_price = max(1, base_price - discount_rub - bonus_used)

    order = Order(
        order_number=f"ORD-{secrets.randbelow(900000) + 100000}",
        buyer_id=user.id,
        beneficiary_id=beneficiary_id,
        tariff_code=tariff["code"],
        tariff_title=tariff["title"],
        base_price_rub=base_price,
        discount_rub=discount_rub,
        bonus_used=bonus_used,
        final_price_rub=final_price,
        promo_code=promo_norm,
        payment_method=payload.payment_method,
        status="pending",
        auto_renew=not tariff["is_booster"],
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return {"order": _serialize_order(order)}


@app.post("/api/orders/{order_id}/confirm-demo")
def confirm_order_demo(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not settings.ENABLE_DEMO_LOGIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Демо-подтверждение заказов отключено в боевом режиме.",
        )
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.buyer_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа к этому заказу.")
    if order.status == "paid":
        return {"order": _serialize_order(order), "receipt_demo": order.receipt_demo}

    tariff = TARIFF_MAP[order.tariff_code]
    buyer = db.get(User, order.buyer_id)
    beneficiary = db.get(User, order.beneficiary_id)
    if not buyer or not beneficiary:
        raise HTTPException(status_code=404, detail="Пользователь заказа не найден.")

    # Deduct bonuses from buyer
    if order.bonus_used > 0:
        actual_deduct = min(order.bonus_used, buyer.bonus_points or 0)
        if actual_deduct > 0:
            _add_bonus(db, buyer, -actual_deduct, "order_spend", f"Оплата заказа {order.order_number} бонусами")

    now = utcnow()
    if tariff["is_booster"]:
        sub = _get_active_subscription(db, beneficiary.id)
        if not sub:
            sub = Subscription(
                user_id=beneficiary.id,
                tariff_code="booster",
                subjects=beneficiary.subjects or ["math", "inf"],
                status="active",
                starts_at=now,
                expires_at=now + timedelta(days=30),
                auto_renew=False,
                messages_limit=15,
                part2_limit=tariff["part2_limit"],
                voice_minutes_limit=tariff["voice_minutes_limit"],
            )
            db.add(sub)
            db.flush()
        else:
            sub.part2_limit += tariff["part2_limit"]
            sub.voice_minutes_limit += tariff["voice_minutes_limit"]
    else:
        sub = Subscription(
            user_id=beneficiary.id,
            tariff_code=tariff["code"],
            subjects=tariff["subjects"],
            status="active",
            starts_at=now,
            expires_at=now + timedelta(days=tariff["duration_days"]),
            auto_renew=order.auto_renew,
            messages_limit=tariff["messages_limit"],
            part2_limit=tariff["part2_limit"],
            voice_minutes_limit=tariff["voice_minutes_limit"],
        )
        db.add(sub)
        db.flush()

    # SBP cashback bonus
    if order.payment_method == "sbp":
        _add_bonus(db, buyer, 30, "sbp_bonus", f"Бонус за оплату по СБП ({order.order_number})")

    # Referral first-payment reward (+150 student, +150 referrer), with anti-self-referral guard
    if beneficiary.referred_by_id and not beneficiary.referral_bonus_paid and not tariff["is_booster"]:
        referrer = db.get(User, beneficiary.referred_by_id)
        if referrer and referrer.id != beneficiary.id and referrer.id != buyer.id:
            _add_bonus(db, beneficiary, 150, "referral_reward", "Реферальный бонус за первую оплату")
            _add_bonus(db, referrer, 150, "referral_reward", f"Реферальный бонус за друга ({beneficiary.name})")
            beneficiary.referral_bonus_paid = True

    receipt = {
        "fiscal_mode": "54-FZ-DEMO",
        "receipt_id": f"CHK-{secrets.randbelow(900000) + 100000}",
        "order_number": order.order_number,
        "item": order.tariff_title,
        "amount_rub": order.final_price_rub,
        "payment_method": order.payment_method,
        "tax_system": "УСН Доходы 6%",
        "issued_at": now.isoformat(),
        "note": "Демо-чек (без реального списания).",
    }

    order.status = "paid"
    order.paid_at = now
    order.subscription_id = sub.id
    order.receipt_demo = receipt
    db.commit()
    db.refresh(order)
    return {"order": _serialize_order(order), "receipt_demo": receipt}


@app.get("/api/orders")
def list_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = list(
        db.scalars(
            select(Order)
            .where((Order.buyer_id == user.id) | (Order.beneficiary_id == user.id))
            .order_by(desc(Order.id))
        )
    )
    active_sub = _get_active_subscription(db, user.id)
    return {
        "orders": [_serialize_order(o) for o in orders],
        "active_subscription": _serialize_subscription(active_sub),
    }


@app.post("/api/orders/{order_id}/cancel-renew")
def cancel_order_renew(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.buyer_id != user.id and order.beneficiary_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет доступа к этому заказу.")
    order.auto_renew = False
    if order.subscription_id:
        sub = db.get(Subscription, order.subscription_id)
        if sub:
            sub.auto_renew = False
    db.commit()
    db.refresh(order)
    return {"order": _serialize_order(order)}


# ---------------------------------------------------------------------------
# 7. Parent Cabinet
# ---------------------------------------------------------------------------

@app.post("/api/parent/link")
def parent_link_child(
    payload: ParentLinkIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    code = payload.invite_code.strip().upper()
    child = db.scalar(select(User).where(User.invite_code == code, User.role == "student"))
    if not child:
        raise HTTPException(status_code=404, detail="Ученик с таким кодом приглашения не найден.")
    if child.id == user.id:
        raise HTTPException(status_code=400, detail="Нельзя привязать собственный аккаунт.")
    existing = db.scalar(
        select(ParentLink).where(
            ParentLink.parent_id == user.id,
            ParentLink.child_id == child.id,
        )
    )
    if not existing:
        db.add(ParentLink(parent_id=user.id, child_id=child.id))
        db.commit()
    summary = _build_student_summary(db, child)
    return {
        "child": {
            "id": child.id,
            "name": child.name,
            "grade": child.grade,
            "exam_type": child.exam_type,
            "target_score": child.target_score,
            "stats": {
                "solved_total": summary["solved_total"],
                "accuracy_pct": summary["accuracy_pct"],
                "tests_passed": summary["tests_passed"],
                "streak_days": summary["streak_days"],
                "predicted_scores": summary["predicted_scores"],
            },
            "weak_topics": summary["weak_topics"],
        }
    }


@app.get("/api/parent/children")
def parent_children(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    links = list(db.scalars(select(ParentLink).where(ParentLink.parent_id == user.id)))
    result: list[dict[str, Any]] = []
    now = utcnow()
    week_ago = now - timedelta(days=7)
    all_topics = {t.id: t for t in db.scalars(select(Topic))}
    for lnk in links:
        child = db.get(User, lnk.child_id)
        if not child:
            continue
        summary = _build_student_summary(db, child)
        sub = _get_active_subscription(db, child.id)
        weekly_attempts = db.scalar(
            select(func.count(Attempt.id)).where(
                Attempt.user_id == child.id,
                Attempt.created_at >= week_ago,
            )
        ) or 0
        weekly_correct = db.scalar(
            select(func.count(Attempt.id)).where(
                Attempt.user_id == child.id,
                Attempt.created_at >= week_ago,
                Attempt.correct.is_(True),
            )
        ) or 0
        weekly_tests = db.scalar(
            select(func.count(TestSubmission.id)).where(
                TestSubmission.user_id == child.id,
                TestSubmission.created_at >= week_ago,
            )
        ) or 0

        child_exams = list(
            db.scalars(
                select(MockExam)
                .where(MockExam.user_id == child.id, MockExam.status == "finished")
                .order_by(desc(MockExam.finished_at), desc(MockExam.id))
                .limit(10)
            )
        )
        mock_exams_list = [
            {
                "exam_id": e.id,
                "subject": e.subject,
                "exam_type": e.exam_type,
                "correct_count": e.correct_count,
                "total": e.total,
                "scaled_score": e.scaled_score,
                "grade_oge": e.grade_oge,
                "weak_topics": [
                    all_topics[w_tid].title if w_tid in all_topics else w_tid
                    for w_tid in (e.weak_topic_ids or [])
                ],
                "finished_at": e.finished_at.isoformat() if e.finished_at else None,
            }
            for e in child_exams
        ]

        four_weeks_ago = now - timedelta(days=28)
        recent_attempts = list(
            db.scalars(
                select(Attempt).where(
                    Attempt.user_id == child.id,
                    Attempt.created_at >= four_weeks_ago,
                )
            )
        )
        recent_tests = list(
            db.scalars(
                select(TestSubmission).where(
                    TestSubmission.user_id == child.id,
                    TestSubmission.created_at >= four_weeks_ago,
                )
            )
        )

        cur_math = int(summary["predicted_scores"].get("math", 45))
        cur_inf = int(summary["predicted_scores"].get("inf", 45))
        weekly_dynamics: list[dict[str, Any]] = []
        # Compute 4 sequential 7-day buckets (oldest -> current week)
        raw_buckets: list[dict[str, Any]] = []
        for idx in range(3, -1, -1):
            w_end = now - timedelta(days=idx * 7)
            w_start = w_end - timedelta(days=7)
            b_att = [a for a in recent_attempts if w_start <= a.created_at < w_end]
            b_ok = sum(1 for a in b_att if a.correct)
            b_tests = sum(
                1 for ts in recent_tests
                if w_start <= ts.created_at < w_end and ts.passed
            )
            b_exams_math = [
                e.scaled_score for e in child_exams
                if e.finished_at and w_start <= e.finished_at < w_end
                and e.subject == "math" and e.exam_type == "ege"
            ]
            b_exams_inf = [
                e.scaled_score for e in child_exams
                if e.finished_at and w_start <= e.finished_at < w_end
                and e.subject == "inf" and e.exam_type == "ege"
            ]
            end_lbl = w_end.strftime("%d.%m")
            start_lbl = w_start.strftime("%d.%m")
            raw_buckets.append({
                "label": "Эта нед." if idx == 0 else f"{start_lbl}–{end_lbl}",
                "attempts": len(b_att),
                "correct": b_ok,
                "accuracy_pct": round(b_ok / len(b_att) * 100) if b_att else 0,
                "tests_passed": b_tests,
                "exam_math": round(sum(b_exams_math) / len(b_exams_math)) if b_exams_math else None,
                "exam_inf": round(sum(b_exams_inf) / len(b_exams_inf)) if b_exams_inf else None,
            })

        # Derive historical score trend backwards from current predicted scores
        m_val = cur_math
        i_val = cur_inf
        scored_rev: list[tuple[int, int]] = []
        for idx_rev in range(3, -1, -1):
            b = raw_buckets[idx_rev]
            if idx_rev == 3:
                scored_rev.append((cur_math, cur_inf))
            else:
                next_b = raw_buckets[idx_rev + 1]
                step_m = 2 + (2 if next_b["tests_passed"] > 0 else 0) + (1 if next_b["attempts"] >= 5 else 0)
                step_i = 2 + (2 if next_b["tests_passed"] > 0 else 0) + (1 if next_b["attempts"] >= 5 else 0)
                m_val = b["exam_math"] if b["exam_math"] is not None else max(35, min(98, m_val - step_m))
                i_val = b["exam_inf"] if b["exam_inf"] is not None else max(35, min(98, i_val - step_i))
                scored_rev.append((m_val, i_val))
        scored_fwd = list(reversed(scored_rev))
        for idx_b, b in enumerate(raw_buckets):
            weekly_dynamics.append({
                "label": b["label"],
                "attempts": b["attempts"],
                "correct": b["correct"],
                "accuracy_pct": b["accuracy_pct"],
                "tests_passed": b["tests_passed"],
                "score_math": scored_fwd[idx_b][0],
                "score_inf": scored_fwd[idx_b][1],
            })

        # Activity heatmap (last 28 days) + pace traffic light + recent milestones
        child_lectures = list(
            db.scalars(
                select(LectureCompletion).where(
                    LectureCompletion.user_id == child.id,
                    LectureCompletion.completed_at >= four_weeks_ago,
                )
            )
        )
        day_counts: dict[str, int] = {}
        for a in recent_attempts:
            dk = a.created_at.date().isoformat()
            day_counts[dk] = day_counts.get(dk, 0) + 1
        for ts in recent_tests:
            dk = ts.created_at.date().isoformat()
            day_counts[dk] = day_counts.get(dk, 0) + 2
        for lc in child_lectures:
            dk = lc.completed_at.date().isoformat()
            day_counts[dk] = day_counts.get(dk, 0) + 2

        today_d = date.today()
        activity_heatmap: list[dict[str, Any]] = []
        for offset in range(27, -1, -1):
            dd = today_d - timedelta(days=offset)
            cnt = int(day_counts.get(dd.isoformat(), 0))
            lvl = 0 if cnt == 0 else (1 if cnt <= 2 else (2 if cnt <= 5 else 3))
            activity_heatmap.append({
                "date": dd.isoformat(),
                "label": dd.strftime("%d.%m"),
                "count": cnt,
                "level": lvl,
            })

        streak_now = int(summary["streak_days"] or 0)
        if weekly_attempts >= 15 or weekly_tests >= 2 or streak_now >= 5:
            pace_status = {
                "code": "great",
                "label": "Отличный рывок",
                "hint": "Регулярный высокий темп — так держать!",
            }
        elif weekly_attempts >= 3 or weekly_tests >= 1:
            pace_status = {
                "code": "on_track",
                "label": "Идёт по плану",
                "hint": "Хороший рабочий ритм. Можно добавить 1–2 повторения SM-2.",
            }
        else:
            pace_status = {
                "code": "needs_support",
                "label": "Нужна поддержка",
                "hint": "На этой неделе мало занятий — поддержите ребёнка мягко, без давления.",
            }

        milestones: list[dict[str, Any]] = []
        for e in child_exams[:3]:
            subj_lbl = "Математика" if e.subject == "math" else "Информатика"
            sc = f"Оценка {e.grade_oge}" if e.exam_type == "oge" else f"{e.scaled_score}/100"
            milestones.append({
                "kind": "mock_exam",
                "title": f"Пробник {e.exam_type.upper()} · {subj_lbl}: {sc}",
                "date": e.finished_at.isoformat() if e.finished_at else None,
            })
        for ts in sorted(recent_tests, key=lambda x: x.created_at, reverse=True)[:3]:
            if ts.passed:
                t_obj = all_topics.get(ts.topic_id)
                milestones.append({
                    "kind": "test_passed",
                    "title": f"Зачёт по теме «{t_obj.title if t_obj else ts.topic_id}» ({ts.score_pct}%)",
                    "date": ts.created_at.isoformat(),
                })
        milestones.sort(key=lambda x: x["date"] or "", reverse=True)
        recent_milestones = milestones[:5]

        # NOTE: AI chat history is intentionally NOT included for student privacy
        result.append({
            "id": child.id,
            "name": child.name,
            "email": child.email,
            "grade": child.grade,
            "exam_type": child.exam_type,
            "subjects": child.subjects,
            "target_score": child.target_score,
            "stats": {
                "solved_total": summary["solved_total"],
                "accuracy_pct": summary["accuracy_pct"],
                "tests_passed": summary["tests_passed"],
                "streak_days": summary["streak_days"],
                "predicted_scores": summary["predicted_scores"],
            },
            "weak_topics": summary["weak_topics"],
            "topics_progress": summary["topics_progress"],
            "subscription": _serialize_subscription(sub),
            "mock_exams": mock_exams_list,
            "weekly_dynamics": weekly_dynamics,
            "activity_heatmap": activity_heatmap,
            "pace_status": pace_status,
            "recent_milestones": recent_milestones,
            "weekly_report": {
                "attempts": weekly_attempts,
                "correct": weekly_correct,
                "accuracy_pct": round(weekly_correct / weekly_attempts * 100) if weekly_attempts else 0,
                "tests_taken": weekly_tests,
                "summary_text": (
                    f"За последние 7 дней: {weekly_attempts} попыток "
                    f"({weekly_correct} верных), {weekly_tests} контрольных. "
                    f"Приоритет: {summary['weak_topics'][0]['title'] if summary['weak_topics'] else 'закрепление пройденного'}."
                ),
            },
        })
    return {"children": result}


# ---------------------------------------------------------------------------
# 7b. In-site Notifications & Entrance Diagnostic
# ---------------------------------------------------------------------------

def _create_notification(
    db: Session,
    user_id: int,
    kind: str,
    title: str,
    body: str,
    action_tab: str | None = None,
    action_topic_id: str | None = None,
    dedup_key: str | None = None,
) -> Notification | None:
    if dedup_key:
        exists = db.scalar(
            select(Notification.id).where(
                Notification.user_id == user_id,
                Notification.dedup_key == dedup_key,
            )
        )
        if exists is not None:
            return None
    item = Notification(
        user_id=user_id,
        kind=kind,
        title=title[:160],
        body=body,
        action_tab=action_tab,
        action_topic_id=action_topic_id,
        dedup_key=dedup_key[:96] if dedup_key else None,
        is_read=False,
    )
    db.add(item)
    return item


def _notify_linked_parents(
    db: Session,
    child: User,
    kind: str,
    title: str,
    body: str,
    dedup_key_prefix: str | None = None,
) -> None:
    parent_ids = list(
        db.scalars(select(ParentLink.parent_id).where(ParentLink.child_id == child.id))
    )
    for pid in parent_ids:
        dk = f"{dedup_key_prefix}:{pid}" if dedup_key_prefix else None
        _create_notification(
            db,
            pid,
            kind,
            title,
            body,
            action_tab="parent",
            dedup_key=dk,
        )


def _ensure_smart_notifications(db: Session, user: User) -> None:
    today_d = date.today()
    today_s = today_d.isoformat()
    iso_cal = today_d.isocalendar()
    iso_week = f"{iso_cal.year}-W{iso_cal.week:02d}"
    now = utcnow()
    created = False

    if user.role == "student":
        due_cnt = db.scalar(
            select(func.count(SpacedReview.id)).where(
                SpacedReview.user_id == user.id,
                SpacedReview.next_review_at <= now,
            )
        ) or 0
        if due_cnt > 0:
            if _create_notification(
                db,
                user.id,
                "review_due",
                f"Пора повторить {due_cnt} тем(ы) по SM-2",
                "Интервальные повторения уже ждут в разделе «Сегодня» — это займёт ~10 минут и закрепит память.",
                action_tab="today",
                dedup_key=f"sm2:{user.id}:{today_s}",
            ):
                created = True
        if (user.streak_days or 0) >= 3:
            if _create_notification(
                db,
                user.id,
                "streak",
                f"Серия занятий: {user.streak_days} дн. подряд!",
                "Отличный темп! Продолжай заниматься каждый день, чтобы копить достижения и бонусы.",
                action_tab="achievements",
                dedup_key=f"streak:{user.id}:{iso_week}",
            ):
                created = True
        diag = user.diag if isinstance(user.diag, dict) else None
        if not (diag and diag.get("completed_at")):
            if _create_notification(
                db,
                user.id,
                "diagnostic",
                "Пройди входную диагностику за 5 минут",
                "Реши 6 задач — платформа сама определит слабые темы, соберёт план и начислит +35 бонусов.",
                action_tab="today",
                dedup_key=f"diag-tip:{user.id}",
            ):
                created = True
    elif user.role == "parent":
        links = list(db.scalars(select(ParentLink).where(ParentLink.parent_id == user.id)))
        week_ago = now - timedelta(days=7)
        for lnk in links:
            child = db.get(User, lnk.child_id)
            if not child:
                continue
            dk = f"parent-week:{user.id}:{child.id}:{iso_week}"
            exists = db.scalar(
                select(Notification.id).where(
                    Notification.user_id == user.id,
                    Notification.dedup_key == dk,
                )
            )
            if exists is not None:
                continue
            w_att = db.scalar(
                select(func.count(Attempt.id)).where(
                    Attempt.user_id == child.id,
                    Attempt.created_at >= week_ago,
                )
            ) or 0
            w_ok = db.scalar(
                select(func.count(Attempt.id)).where(
                    Attempt.user_id == child.id,
                    Attempt.created_at >= week_ago,
                    Attempt.correct.is_(True),
                )
            ) or 0
            acc = round(w_ok / w_att * 100) if w_att else 0
            summary = _build_student_summary(db, child)
            weak_name = (
                summary["weak_topics"][0]["title"]
                if summary["weak_topics"]
                else "закрепление пройденного"
            )
            _create_notification(
                db,
                user.id,
                "parent_weekly",
                f"Недельная сводка: {child.name}",
                (
                    f"За 7 дней: {w_att} попыток ({acc}% верных). "
                    f"Прогноз: Математика {summary['predicted_scores'].get('math', 0)}, "
                    f"Информатика {summary['predicted_scores'].get('inf', 0)}. "
                    f"Приоритет: {weak_name}."
                ),
                action_tab="parent",
                dedup_key=dk,
            )
            created = True

    if created:
        db.commit()


class NotificationReadIn(BaseModel):
    notification_id: int | None = None


@app.get("/api/notifications")
def list_notifications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_smart_notifications(db, user)
    items = list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(desc(Notification.created_at), desc(Notification.id))
            .limit(30)
        )
    )
    unread_count = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id,
            Notification.is_read.is_(False),
        )
    ) or 0
    return {
        "unread_count": int(unread_count),
        "items": [
            {
                "id": n.id,
                "kind": n.kind,
                "title": n.title,
                "body": n.body,
                "action_tab": n.action_tab,
                "action_topic_id": n.action_topic_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@app.post("/api/notifications/read")
def mark_notifications_read(
    payload: NotificationReadIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.notification_id is not None:
        item = db.scalar(
            select(Notification).where(
                Notification.id == payload.notification_id,
                Notification.user_id == user.id,
            )
        )
        if item:
            item.is_read = True
            db.commit()
    else:
        items = list(
            db.scalars(
                select(Notification).where(
                    Notification.user_id == user.id,
                    Notification.is_read.is_(False),
                )
            )
        )
        for n in items:
            n.is_read = True
        if items:
            db.commit()

    unread_count = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id,
            Notification.is_read.is_(False),
        )
    ) or 0
    return {"unread_count": int(unread_count)}


class DiagnosticAnswerIn(BaseModel):
    task_id: int
    answer: str = ""


class DiagnosticSubmitIn(BaseModel):
    exam_type: Literal["ege", "oge"] = "ege"
    target_score: int = Field(default=80, ge=30, le=100)
    hours_per_week: int = Field(default=4, ge=1, le=30)
    answers: list[DiagnosticAnswerIn]


@app.get("/api/diagnostic/start")
def diagnostic_start(
    exam_type: Literal["ege", "oge"] | None = Query(default=None),
    subjects: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ex = (exam_type or user.exam_type or "ege").lower()
    if subjects:
        subj_list = [s.strip().lower() for s in subjects.split(",") if s.strip().lower() in ("math", "inf")]
    else:
        subj_list = [s for s in (user.subjects or ["math", "inf"]) if s in ("math", "inf")]
    if not subj_list:
        subj_list = ["math", "inf"]

    per_subj = 3 if len(subj_list) >= 2 else 6
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    selected_tasks: list[Task] = []
    for subj in subj_list[:2]:
        pool = list(
            db.scalars(
                select(Task)
                .where(
                    Task.exam_type == ex,
                    Task.subject == subj,
                    Task.is_active.is_(True),
                    Task.difficulty.in_([1, 2]),
                )
                .order_by(Task.difficulty, Task.topic_id, Task.id)
            )
        )
        used_topics: set[str] = set()
        picked: list[Task] = []
        for t in pool:
            if t.topic_id not in used_topics:
                picked.append(t)
                used_topics.add(t.topic_id)
                if len(picked) >= per_subj:
                    break
        if len(picked) < per_subj:
            picked_ids = {t.id for t in picked}
            for t in pool:
                if t.id not in picked_ids:
                    picked.append(t)
                    if len(picked) >= per_subj:
                        break
        selected_tasks.extend(picked)

    return {
        "exam_type": ex,
        "subjects": subj_list,
        "target_score": user.target_score or 80,
        "tasks": [
            {
                "id": t.id,
                "topic_id": t.topic_id,
                "topic_title": topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id,
                "subject": t.subject,
                "kim_number": t.kim_number,
                "difficulty": t.difficulty,
                "statement_md": t.statement_md,
            }
            for t in selected_tasks
        ],
    }


@app.post("/api/diagnostic/submit")
def diagnostic_submit(
    payload: DiagnosticSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.answers:
        raise HTTPException(status_code=400, detail="Передайте хотя бы один ответ диагностики.")

    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    details: list[dict[str, Any]] = []
    correct_count = 0
    weak_set: list[str] = []
    strong_set: list[str] = []
    wrong_topics: set[str] = set()
    right_topics: set[str] = set()

    for ans in payload.answers:
        task = db.get(Task, ans.task_id)
        if not task:
            continue
        is_ok = _answers_match(ans.answer, task.answer) if ans.answer.strip() else False
        if is_ok:
            correct_count += 1
            right_topics.add(task.topic_id)
        else:
            wrong_topics.add(task.topic_id)
        details.append({
            "task_id": task.id,
            "topic_id": task.topic_id,
            "topic_title": topic_map[task.topic_id].title if task.topic_id in topic_map else task.topic_id,
            "subject": task.subject,
            "user_answer": ans.answer,
            "expected_answer": task.answer,
            "correct": is_ok,
        })

    if not details:
        raise HTTPException(status_code=400, detail="Не найдено ни одной валидной задачи для проверки.")

    for d in details:
        tid = d["topic_id"]
        if tid in wrong_topics and tid not in weak_set:
            weak_set.append(tid)
        elif tid not in wrong_topics and tid in right_topics and tid not in strong_set:
            strong_set.append(tid)

    total = len(details)
    accuracy_pct = round(correct_count / total * 100)

    # Assemble priority personal plan (up to 6 topics)
    priority_plan: list[dict[str, Any]] = []
    added_tids: set[str] = set()
    for tid in weak_set:
        t = topic_map.get(tid)
        if not t:
            continue
        priority_plan.append({
            "topic_id": tid,
            "title": t.title,
            "subject": t.subject,
            "kim_number": t.kim_number,
            "estimated_minutes": t.estimated_minutes,
            "reason": "Ошибка в диагностике — разобрать в первую очередь",
            "priority": True,
        })
        added_tids.add(tid)

    done_lectures = set(
        db.scalars(select(LectureCompletion.topic_id).where(LectureCompletion.user_id == user.id))
    )
    fallback_topics = [
        t for t in sorted(topic_map.values(), key=lambda x: (x.order_index, x.id))
        if t.exam_type == payload.exam_type and t.id not in added_tids and t.id not in done_lectures
    ]
    for t in fallback_topics:
        if len(priority_plan) >= 6:
            break
        priority_plan.append({
            "topic_id": t.id,
            "title": t.title,
            "subject": t.subject,
            "kim_number": t.kim_number,
            "estimated_minutes": t.estimated_minutes,
            "reason": "Базовая тема выбранного трека",
            "priority": False,
        })
        added_tids.add(t.id)

    prev_diag = user.diag if isinstance(user.diag, dict) else None
    prev_completed = bool(prev_diag and prev_diag.get("completed_at"))
    now_iso = utcnow().isoformat()

    user.exam_type = payload.exam_type
    user.target_score = payload.target_score
    user.diag = {
        "completed_at": now_iso,
        "exam_type": payload.exam_type,
        "target_score": payload.target_score,
        "hours_per_week": payload.hours_per_week,
        "correct_count": correct_count,
        "total": total,
        "accuracy_pct": accuracy_pct,
        "weak_topics": weak_set,
        "strong_topics": strong_set,
        "priority_topics": [p["topic_id"] for p in priority_plan],
    }

    bonus_awarded = 0
    if not prev_completed:
        bonus_awarded = 35
        _add_bonus(
            db,
            user,
            bonus_awarded,
            "diagnostic_complete",
            "Входная диагностика и персональный план",
        )

    _touch_streak(user)
    _create_notification(
        db,
        user.id,
        "diagnostic",
        f"Персональный план готов ({accuracy_pct}%)",
        (
            f"Диагностика пройдена: {correct_count}/{total}. "
            f"Слабых тем: {len(weak_set)}. "
            + (f"Начислено +{bonus_awarded} бонусов!" if bonus_awarded else "План на сегодня обновлён.")
        ),
        action_tab="today",
    )
    _notify_linked_parents(
        db,
        user,
        "diagnostic",
        f"Диагностика пройдена: {user.name}",
        f"{payload.exam_type.upper()}: {correct_count}/{total} ({accuracy_pct}%). Слабых тем для фокуса: {len(weak_set)}.",
    )
    db.add(
        AnalyticsEvent(
            user_id=user.id,
            event="diagnostic_complete",
            meta={
                "exam_type": payload.exam_type,
                "accuracy_pct": accuracy_pct,
                "weak_count": len(weak_set),
            },
        )
    )
    db.commit()

    return {
        "correct_count": correct_count,
        "total": total,
        "accuracy_pct": accuracy_pct,
        "weak_topics": [
            {
                "topic_id": tid,
                "title": topic_map[tid].title if tid in topic_map else tid,
                "subject": topic_map[tid].subject if tid in topic_map else "math",
            }
            for tid in weak_set
        ],
        "strong_topics": [
            {
                "topic_id": tid,
                "title": topic_map[tid].title if tid in topic_map else tid,
                "subject": topic_map[tid].subject if tid in topic_map else "math",
            }
            for tid in strong_set
        ],
        "priority_plan": priority_plan,
        "details": details,
        "bonus_awarded": bonus_awarded,
        "diag": user.diag,
    }


# ---------------------------------------------------------------------------
# 7c. Weak-Spot Sprint & 3-Day Pre-Exam Memo
# ---------------------------------------------------------------------------

class SprintSubmitIn(BaseModel):
    answers: list[TestAnswerItem]


@app.post("/api/sprint/start")
def sprint_start(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    weak_tids: list[str] = []

    # 1. Wrong attempts
    wrong_rows = list(
        db.scalars(
            select(Attempt.topic_id)
            .where(Attempt.user_id == user.id, Attempt.correct.is_(False))
            .order_by(desc(Attempt.created_at))
            .limit(40)
        )
    )
    for tid in wrong_rows:
        if tid in topic_map and tid not in weak_tids:
            weak_tids.append(tid)

    # 2. Diagnostic weak topics
    if isinstance(user.diag, dict):
        for tid in user.diag.get("weak_topics") or []:
            if tid in topic_map and tid not in weak_tids:
                weak_tids.append(tid)

    # 3. Failed topic tests
    failed_tests = list(
        db.scalars(
            select(TestSubmission.topic_id)
            .where(TestSubmission.user_id == user.id, TestSubmission.passed.is_(False))
            .order_by(desc(TestSubmission.created_at))
            .limit(20)
        )
    )
    for tid in failed_tests:
        if tid in topic_map and tid not in weak_tids:
            weak_tids.append(tid)

    # Fallback to user's exam_type topics if fewer than 5 weak topics
    ex = (user.exam_type or "ege").lower()
    for t in sorted(topic_map.values(), key=lambda x: (x.exam_type != ex, x.order_index, x.id)):
        if len(weak_tids) >= 5:
            break
        if t.id not in weak_tids:
            weak_tids.append(t.id)

    picked: list[Task] = []
    picked_ids: set[int] = set()
    for tid in weak_tids:
        if len(picked) >= 5:
            break
        task = db.scalar(
            select(Task)
            .where(Task.topic_id == tid, Task.is_active.is_(True), Task.id.notin_(picked_ids or {-1}))
            .order_by(Task.difficulty, Task.id)
        )
        if task:
            picked.append(task)
            picked_ids.add(task.id)

    if len(picked) < 5:
        extra = list(
            db.scalars(
                select(Task)
                .where(Task.is_active.is_(True), Task.id.notin_(picked_ids or {-1}))
                .order_by(Task.difficulty, Task.id)
                .limit(5 - len(picked))
            )
        )
        picked.extend(extra)

    return {
        "tasks": [
            {
                "id": t.id,
                "topic_id": t.topic_id,
                "topic_title": topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id,
                "subject": t.subject,
                "kim_number": t.kim_number,
                "difficulty": t.difficulty,
                "statement_md": t.statement_md,
            }
            for t in picked
        ]
    }


@app.post("/api/sprint/submit")
def sprint_submit(
    payload: SprintSubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.answers:
        raise HTTPException(status_code=400, detail="Передайте ответы спринта.")
    topic_map = {t.id: t for t in db.scalars(select(Topic))}
    correct_count = 0
    details: list[dict[str, Any]] = []
    now = utcnow()
    for ans in payload.answers[:5]:
        task = db.get(Task, ans.task_id)
        if not task:
            continue
        ok = _answers_match(ans.answer, task.answer) if ans.answer.strip() else False
        if ok:
            correct_count += 1
        db.add(
            Attempt(
                user_id=user.id,
                task_id=task.id,
                topic_id=task.topic_id,
                user_answer=ans.answer.strip(),
                correct=ok,
                used_hints=0,
            )
        )
        if ok:
            rev = db.scalar(
                select(SpacedReview).where(SpacedReview.user_id == user.id, SpacedReview.topic_id == task.topic_id)
            )
            if rev and rev.next_review_at <= now:
                rev.stage = min(len(REVIEW_INTERVALS) - 1, rev.stage + 1)
                rev.interval_days = REVIEW_INTERVALS[rev.stage]
                rev.next_review_at = now + timedelta(days=rev.interval_days)
                rev.updated_at = now
        details.append({
            "task_id": task.id,
            "topic_title": topic_map[task.topic_id].title if task.topic_id in topic_map else task.topic_id,
            "correct": ok,
            "expected_answer": task.answer,
        })

    total = len(details)
    perfect = total >= 5 and correct_count == total
    bonus_awarded = 0
    if perfect:
        bonus_awarded = 30
        _add_bonus(db, user, bonus_awarded, "weak_sprint_perfect", "Спринт слабых мест 5/5 (100%)")
        _notify_linked_parents(
            db,
            user,
            "test_passed",
            f"Спринт закрыт на 100%: {user.name}",
            "Все 5 задач из слабых тем решены верно без подсказок!",
        )
    _touch_streak(user)
    db.commit()
    return {
        "correct_count": correct_count,
        "total": total,
        "perfect": perfect,
        "bonus_awarded": bonus_awarded,
        "details": details,
    }


@app.get("/api/exam-memo")
def get_exam_memo(user: User = Depends(get_current_user)):
    """Short formula/algorithm memo unlocked strictly within 3 days of exam_date."""
    if not user.exam_date:
        return {
            "unlocked": False,
            "days_left": None,
            "reason": "Укажи дату экзамена в «Профиле» — краткая памятка откроется ровно за 3 дня до экзамена (принцип «без шпор»).",
        }
    days_left = (user.exam_date - date.today()).days
    if days_left > 3 or days_left < -1:
        return {
            "unlocked": False,
            "days_left": days_left,
            "reason": f"Без шпор! Краткая памятка откроется за 3 дня до экзамена (осталось {max(0, days_left)} дн.).",
        }
    return {
        "unlocked": True,
        "days_left": max(0, days_left),
        "sections": [
            {
                "title": "Алгебра и анализ",
                "items": [
                    "D = b² − 4ac;  x₁,₂ = (−b ± √D) / (2a)",
                    "Виет: x₁ + x₂ = −b/a,  x₁·x₂ = c/a",
                    "logₐ(b·c) = logₐb + logₐc  (ОДЗ: a>0, a≠1, b>0)",
                    "(u·v)' = u'v + uv';  экстремум: смена знака f'(x)",
                ],
            },
            {
                "title": "Геометрия и тригонометрия",
                "items": [
                    "sin²α + cos²α = 1;  sin 2α = 2 sin α cos α",
                    "S△ = ½·a·h = ½·a·b·sin γ;  Sтрап = ½·(a+b)·h",
                    "Подобие: площади как k², объёмы как k³",
                    "Теорема косинусов: c² = a² + b² − 2ab cos γ",
                ],
            },
            {
                "title": "Python и алгоритмы",
                "items": [
                    "range(start, stop, step) — stop НЕ входит!",
                    "n // k — целая часть;  n % k — остаток",
                    "int(s, base) — в 10-чную;  bin(n).count('1') — единицы",
                    "@lru_cache(None) — кэш рекурсии для теории игр №19–21",
                ],
            },
            {
                "title": "Логика, кодирование и графы",
                "items": [
                    "A → B ложно только при A=1, B=0",
                    "НЕ(A И B) = НЕ A ИЛИ НЕ B (закон де Моргана)",
                    "Условие Фано: ни один код не является началом другого",
                    "|A ∪ B| = |A| + |B| − |A ∩ B|",
                ],
            },
        ],
    }


# ---------------------------------------------------------------------------
# 8. Admin API
# ---------------------------------------------------------------------------

@app.get("/api/admin/overview")
def admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users_total = db.scalar(select(func.count(User.id))) or 0
    students_total = db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0
    tasks_total = db.scalar(select(func.count(Task.id))) or 0
    tasks_active = db.scalar(select(func.count(Task.id)).where(Task.is_active.is_(True))) or 0
    attempts_total = db.scalar(select(func.count(Attempt.id))) or 0
    tests_total = db.scalar(select(func.count(TestSubmission.id))) or 0
    leads_total = db.scalar(select(func.count(Lead.id))) or 0
    orders_paid = db.scalar(select(func.count(Order.id)).where(Order.status == "paid")) or 0
    revenue_rub = db.scalar(
        select(func.coalesce(func.sum(Order.final_price_rub), 0)).where(Order.status == "paid")
    ) or 0
    return {
        "users_total": users_total,
        "students_total": students_total,
        "tasks_total": tasks_total,
        "tasks_active": tasks_active,
        "attempts_total": attempts_total,
        "tests_total": tests_total,
        "leads_total": leads_total,
        "orders_paid": orders_paid,
        "revenue_rub": int(revenue_rub),
    }


@app.get("/api/admin/tasks")
def admin_list_tasks(
    topic_id: str | None = None,
    subject: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(Task).order_by(desc(Task.id)).limit(limit)
    if topic_id:
        stmt = stmt.where(Task.topic_id == topic_id)
    if subject:
        stmt = stmt.where(Task.subject == subject)
    tasks = list(db.scalars(stmt))
    return [_serialize_task_admin(t) for t in tasks]


@app.post("/api/admin/tasks/generate")
def admin_generate_tasks(
    payload: AdminGenerateIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    topics = list(db.scalars(select(Topic).where(Topic.subject == payload.subject)))
    created: list[dict[str, Any]] = []
    for t in topics:
        counts = {
            1: max(1, payload.count_per_topic // 3 + (1 if payload.count_per_topic % 3 >= 1 else 0)),
            2: max(0, payload.count_per_topic // 3 + (1 if payload.count_per_topic % 3 >= 2 else 0)),
            3: max(0, payload.count_per_topic // 3),
        }
        batch = generate_batch_for_topic(t.id, counts=counts)
        for item in batch:
            new_t = Task(**item)
            db.add(new_t)
            db.flush()
            created.append(_serialize_task_admin(new_t))
    db.commit()
    return {"created_count": len(created), "tasks": created}


@app.post("/api/admin/tasks")
def admin_create_task(
    payload: AdminTaskCreateIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, payload.topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")
    new_t = Task(
        topic_id=topic.id,
        subject=topic.subject,
        exam_type=topic.exam_type,
        kim_number=payload.kim_number,
        difficulty=payload.difficulty,
        statement_md=payload.statement_md,
        answer=payload.answer,
        solution_md=payload.solution_md,
        hints=payload.hints,
        source=payload.source,
        license=payload.license,
        is_active=payload.is_active,
    )
    db.add(new_t)
    db.commit()
    db.refresh(new_t)
    return {"task": _serialize_task_admin(new_t)}


@app.patch("/api/admin/tasks/{task_id}")
def admin_patch_task(
    task_id: int,
    payload: AdminTaskPatchIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    if payload.is_active is not None:
        task.is_active = payload.is_active
    if payload.source is not None:
        task.source = payload.source
    db.commit()
    db.refresh(task)
    return {"task": _serialize_task_admin(task)}


@app.get("/api/admin/leads")
def admin_list_leads(
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    leads = list(db.scalars(select(Lead).order_by(desc(Lead.id)).limit(limit)))
    return [
        {
            "id": l.id,
            "ticket_number": l.ticket_number,
            "kind": l.kind,
            "name": l.name,
            "email": l.email,
            "contact": l.contact,
            "topic": l.topic,
            "message": l.message,
            "meta": l.meta,
            "status": l.status,
            "created_at": l.created_at.isoformat(),
        }
        for l in leads
    ]


@app.get("/api/admin/funnel")
def admin_funnel(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    landing_views = db.scalar(
        select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event == "landing_view")
    ) or 0
    diag_done = db.scalar(
        select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event == "diagnostic_complete")
    ) or 0
    users_total = db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0
    lectures_completed = db.scalar(select(func.count(LectureCompletion.id))) or 0
    tests_passed = db.scalar(
        select(func.count(TestSubmission.id)).where(TestSubmission.passed.is_(True))
    ) or 0
    mock_exams_finished = db.scalar(
        select(func.count(MockExam.id)).where(MockExam.status == "finished")
    ) or 0
    orders_paid = db.scalar(select(func.count(Order.id)).where(Order.status == "paid")) or 0
    feedback_total = db.scalar(
        select(func.count(Lead.id)).where(Lead.kind == "beta_feedback")
    ) or 0
    return {
        "landing_views": int(landing_views),
        "diagnostic_complete": int(diag_done),
        "students_total": int(users_total),
        "lectures_completed": int(lectures_completed),
        "tests_passed": int(tests_passed),
        "mock_exams_finished": int(mock_exams_finished),
        "orders_paid": int(orders_paid),
        "feedback_total": int(feedback_total),
    }


class BetaFeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    area: str = Field(default="platform", max_length=60)
    message: str = Field(min_length=3, max_length=2000)


@app.post("/api/feedback")
def submit_beta_feedback(
    payload: BetaFeedbackIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit(f"feedback:{user.id}", 10, 60)
    lead = Lead(
        ticket_number=_new_ticket_number(),
        kind="beta_feedback",
        name=user.name,
        email=user.email,
        topic=f"Бета-отзыв ({payload.area}) · {payload.rating}/5",
        message=payload.message.strip(),
        meta={"rating": payload.rating, "area": payload.area, "role": user.role},
        status="new",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"ok": True, "id": lead.id, "ticket_number": lead.ticket_number}


class CodeRunIn(BaseModel):
    code: str = Field(..., min_length=1, max_length=4000)
    stdin: str = Field(default="", max_length=1000)


@app.post("/api/code/run")
def code_run(
    payload: CodeRunIn,
    _current_user: User = Depends(get_current_user),
):
    check_rate_limit(f"code_run:{_current_user.id}", 30, 60)
    return run_python_sandbox(payload.code, payload.stdin)


class TtsIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=2500)
    mascot: Literal["pifagor", "bayt"] = "pifagor"


@app.post("/api/tts")
def tts_synthesize(
    payload: TtsIn,
    _current_user: User = Depends(get_current_user),
):
    if _current_user.role != "admin":
        check_rate_limit(f"tts:{_current_user.id}", 90, 60)
    try:
        audio, media_type, hit, voice = synthesize_speech(payload.text, payload.mascot)
    except (RuntimeError, httpx.HTTPError) as exc:
        logger.warning("TTS unavailable (%s): %s", payload.mascot, exc)
        raise HTTPException(status_code=503, detail="Озвучка временно недоступна.")
    return Response(
        content=audio,
        media_type=media_type,
        headers={
            "X-TTS-Cache": "HIT" if hit else "MISS",
            "X-TTS-Voice": voice,
            "Cache-Control": "private, max-age=86400",
        },
    )
