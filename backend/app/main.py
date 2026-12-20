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
from app.llm_gateway import MASCOT_META, answer_site_assistant, ask_mascot, check_part2_solution
from app.models import (
    Achievement,
    AnalyticsEvent,
    Attempt,
    BonusLedger,
    Lead,
    LectureCompletion,
    MockExam,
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
    password: str = Field(min_length=4, max_length=128)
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
            user.exam_date = date.fromisoformat(payload.exam_date) if payload.exam_date else None
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Некорректный формат exam_date (ожидается YYYY-MM-DD).") from exc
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

    # Build actionable today plan
    today_plan: list[dict[str, Any]] = []
    for r in spaced_list:
        if r["due_now"]:
            today_plan.append({
                "kind": "review",
                "topic_id": r["topic_id"],
                "title": f"Повторить тему «{r['title']}»",
                "subtitle": f"Интервал {r['interval_days']} дн. • прошлый результат {r['last_score_pct']}%",
                "minutes": 10,
            })
    for tp in summary["topics_progress"]:
        if not tp["lecture_completed"]:
            today_plan.append({
                "kind": "lecture",
                "topic_id": tp["topic_id"],
                "title": f"Лекция: {tp['title']}",
                "subtitle": f"{'Кот Пифагор' if tp['subject'] == 'math' else 'Бобёр Байт'} • +{25} бонусов",
                "minutes": tp["estimated_minutes"],
            })
        elif not tp["test_passed"]:
            today_plan.append({
                "kind": "test",
                "topic_id": tp["topic_id"],
                "title": f"Контрольная (9 задач): {tp['title']}",
                "subtitle": "Порог зачёта 70% • +40 бонусов за первый зачёт",
                "minutes": 20,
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
        "today_plan": today_plan[:5],
        "spaced_reviews": spaced_list,
        "topics_progress": summary["topics_progress"],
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


def _assemble_mock_exam_tasks(db: Session, subject: str, exam_type: str) -> tuple[list[Task], dict[str, Topic]]:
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

    for diff, needed in ((1, 4), (2, 4), (3, 2)):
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
    tasks, topic_map = _assemble_mock_exam_tasks(db, payload.subject, payload.exam_type)
    now = utcnow()
    exam = MockExam(
        user_id=user.id,
        subject=payload.subject,
        exam_type=payload.exam_type,
        status="in_progress",
        task_ids=[t.id for t in tasks],
        time_limit_sec=1800,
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
    solution: str = Field(..., min_length=1, max_length=4000)
    max_points: int = Field(default=2, ge=1, le=4)


@app.post("/api/tutor/check-part2")
def tutor_check_part2(
    payload: Part2CheckIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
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
                AnalyticsEvent.event_name == "part2_demo_check",
            )
        ) or 0
        if demo_used >= 3:
            raise HTTPException(
                status_code=429,
                detail="Бесплатные 3 демо-проверки 2-й части использованы. Оформите подписку для продолжения.",
            )
        free_demo = True

    result = check_part2_solution(
        subject=payload.subject,
        kim_number=payload.kim_number,
        statement=payload.statement,
        student_solution=payload.solution,
        max_points=payload.max_points,
    )

    if not result["blocked_cheatsheet"] and result["provider"] != "policy-filter":
        if sub:
            sub.part2_used += 1
        elif free_demo:
            db.add(
                AnalyticsEvent(
                    user_id=user.id,
                    event_name="part2_demo_check",
                    payload={"subject": payload.subject, "kim_number": payload.kim_number},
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
        "achievements": [
            {
                "code": a.code,
                "title": a.title,
                "description": a.description,
                "icon": a.icon,
                "unlocked": a.id in unlocked_rows,
                "unlocked_at": unlocked_rows[a.id].isoformat() if a.id in unlocked_rows else None,
            }
            for a in all_ach
        ],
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
    week_ago = utcnow() - timedelta(days=7)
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


class CodeRunIn(BaseModel):
    code: str = Field(..., min_length=1, max_length=4000)
    stdin: str = Field(default="", max_length=1000)


@app.post("/api/code/run")
def code_run(
    payload: CodeRunIn,
    _current_user: User = Depends(get_current_user),
):
    return run_python_sandbox(payload.code, payload.stdin)


class TtsIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=2500)
    mascot: Literal["pifagor", "bayt"] = "pifagor"


@app.post("/api/tts")
def tts_synthesize(
    payload: TtsIn,
    _current_user: User = Depends(get_current_user),
):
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
