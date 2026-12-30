from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    """Return naive UTC datetime for uniform SQLite and PostgreSQL behavior."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="student")  # student | parent | admin

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    session_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_owner: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    beta_cohort: Mapped[str | None] = mapped_column(String(12), nullable=True, index=True)
    beta_access_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    beta_guardian_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    grade: Mapped[int | None] = mapped_column(Integer, nullable=True, default=11)
    exam_type: Mapped[str] = mapped_column(String(10), nullable=False, default="ege")  # ege | oge
    subjects: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=lambda: ["math", "inf"])
    target_score: Mapped[int | None] = mapped_column(Integer, nullable=True, default=80)
    exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    consent_pdn: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_parent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    age_category: Mapped[str] = mapped_column(String(20), nullable=False, default="adult_18_plus")  # under_14 | age_14_17 | adult_18_plus
    offer_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    offer_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    consent_marketing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_recorded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    parent_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    parent_consent_status: Mapped[str] = mapped_column(String(24), nullable=False, default="not_required")  # not_required | pending | verified | rejected | revoked | expired
    parent_consent_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    parent_stats_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    docs_accepted_version: Mapped[str | None] = mapped_column(String(40), nullable=True)

    referral_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    referred_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    referral_bonus_paid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    invite_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    bonus_points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    streak_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_active_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    diag: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    route_prefs: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class ParentLink(Base):
    __tablename__ = "parent_links"
    __table_args__ = (UniqueConstraint("parent_id", "child_id", name="uq_parent_child"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    child_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class BetaInvitation(Base):
    __tablename__ = "beta_invitations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    age_category: Mapped[str] = mapped_column(String(20), nullable=False)
    cohort: Mapped[str] = mapped_column(String(12), nullable=False)
    guardian_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    consent_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    consent_version: Mapped[str] = mapped_column(String(40), nullable=False)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    access_until: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    used_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class BetaFamilyRequest(Base):
    __tablename__ = "beta_family_requests"
    __table_args__ = (UniqueConstraint("parent_id", "child_id", name="uq_beta_family_pair"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    child_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class BetaDailySpend(Base):
    __tablename__ = "beta_daily_spend"
    # user_id=0 is the global total; both counters are reserved in one transaction.
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cohort: Mapped[str] = mapped_column(String(12), primary_key=True)
    reserved_kopeks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    llm_reserved_kopeks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tts_reserved_kopeks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    llm_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tts_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    tariff_code: Mapped[str] = mapped_column(String(32), nullable=False)  # math_1m, inf_1m, bundle_1m, bundle_3m, bundle_12m
    subjects: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")  # active | expired | cancelled
    starts_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    auto_renew: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    messages_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    messages_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    part2_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    part2_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    voice_minutes_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=25)
    voice_minutes_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tariff_version: Mapped[str] = mapped_column(String(32), nullable=False, default="2026-03")
    terms_version: Mapped[str] = mapped_column(String(40), nullable=False, default="draft-2026-03")
    terms_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    beneficiary_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    tariff_code: Mapped[str] = mapped_column(String(32), nullable=False)
    tariff_title: Mapped[str] = mapped_column(String(120), nullable=False)

    base_price_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    discount_rub: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bonus_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    final_price_rub: Mapped[int] = mapped_column(Integer, nullable=False)

    promo_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    payment_method: Mapped[str] = mapped_column(String(20), nullable=False, default="sbp")  # sbp | card
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")  # pending | paid | failed | cancelled
    payment_env: Mapped[str] = mapped_column(String(16), nullable=False, default="demo")  # demo | sandbox | production
    auto_renew: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    subscription_id: Mapped[int | None] = mapped_column(ForeignKey("subscriptions.id", ondelete="SET NULL"), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)
    payment_method_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    refund_status: Mapped[str | None] = mapped_column(String(24), nullable=True)  # requested | approved | completed | rejected
    refund_amount_rub: Mapped[int | None] = mapped_column(Integer, nullable=True)
    npd_receipt_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    payment_webhook_id: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)
    tariff_version: Mapped[str] = mapped_column(String(32), nullable=False, default="2026-03")
    terms_version: Mapped[str] = mapped_column(String(40), nullable=False, default="draft-2026-03")
    terms_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    receipt_demo: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class BonusLedger(Base):
    __tablename__ = "bonus_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)  # positive earn, negative spend
    reason: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Achievement(Base):
    __tablename__ = "achievements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    icon: Mapped[str] = mapped_column(String(32), nullable=False, default="star")
    bonus_reward: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class UserAchievement(Base):
    __tablename__ = "user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    achievement_id: Mapped[int] = mapped_column(ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # math-1, math-2, inf-1, inf-2
    subject: Mapped[str] = mapped_column(String(10), index=True, nullable=False)  # math | inf
    exam_type: Mapped[str] = mapped_column(String(10), index=True, nullable=False, default="ege")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    kim_number: Mapped[str] = mapped_column(String(20), nullable=False, default="1")
    mascot: Mapped[str] = mapped_column(String(20), nullable=False, default="pifagor")
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_free_trial: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=25)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True, nullable=False)
    subject: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    exam_type: Mapped[str] = mapped_column(String(10), index=True, nullable=False, default="ege")
    kim_number: Mapped[str] = mapped_column(String(20), nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, index=True, nullable=False, default=1)  # 1 | 2 | 3
    statement_md: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(String(255), nullable=False)
    solution_md: Mapped[str] = mapped_column(Text, nullable=False)
    hints: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="legacy_unknown")
    legacy_source: Mapped[str | None] = mapped_column(String(40), nullable=True)
    license: Mapped[str] = mapped_column(String(40), nullable=False, default="unknown")
    origin: Mapped[str] = mapped_column(String(32), nullable=False, default="legacy_unknown")
    rights_status: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown")
    review_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    subject_review_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    editorial_review_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    audio_review_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    commercial_publish_allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    external_ai_allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rights_basis_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    publish_status: Mapped[str] = mapped_column(String(24), nullable=False, default="blocked")
    allowed_channels: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    answer_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    answer_spec: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    family_id: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)
    template_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    seed_value: Mapped[int | None] = mapped_column(Integer, nullable=True)
    parameters: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    raw_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    norm_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    territory: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    term_type: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown")
    valid_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    attribution_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsible_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_version_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True, nullable=False)
    topic_id: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    user_answer: Mapped[str] = mapped_column(String(255), nullable=False)
    correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    used_hints: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class TestSubmission(Base):
    __test__ = False  # SQLAlchemy model, not a pytest test class.
    __tablename__ = "test_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=9)
    score_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    details: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    assessment_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    graded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    scoring_revision: Mapped[str] = mapped_column(String(24), nullable=False, default="v2")
    needs_regrade: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class SpacedReview(Base):
    __tablename__ = "spaced_reviews"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", name="uq_spaced_review_user_topic"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True, nullable=False)
    stage: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # index into [1, 3, 7, 14, 30]
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    next_review_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    last_score_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class LectureCompletion(Base):
    __tablename__ = "lecture_completions"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", name="uq_lecture_user_topic"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True, nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class TutorMessage(Base):
    __tablename__ = "tutor_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject: Mapped[str] = mapped_column(String(10), index=True, nullable=False)  # math | inf
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # user | assistant
    mascot: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    topic_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lecture_segment_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    cache_hit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    blocked_cheatsheet: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    lite_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticket_number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), index=True, nullable=False, default="lead")  # lead | support | parent_report
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    contact: Mapped[str | None] = mapped_column(String(120), nullable=True)
    topic: Mapped[str | None] = mapped_column(String(120), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class MockExam(Base):
    __tablename__ = "mock_exams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject: Mapped[str] = mapped_column(String(10), index=True, nullable=False)  # math | inf
    exam_type: Mapped[str] = mapped_column(String(10), index=True, nullable=False)  # ege | oge
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")  # in_progress | finished
    task_ids: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    mode: Mapped[str] = mapped_column(String(12), nullable=False, default="quick")
    answer_draft: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    draft_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    issued_snapshots: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    time_limit_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=1800)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    primary_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scaled_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    grade_oge: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weak_topic_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    details: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="system")
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    action_tab: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action_topic_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    dedup_key: Mapped[str | None] = mapped_column(String(96), index=True, nullable=True)
    child_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class RateLimitEvent(Base):
    __tablename__ = "rate_limit_events"
    __table_args__ = (
        Index("ix_rate_limit_bucket_created", "bucket", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bucket: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (
        UniqueConstraint("user_id", "kind", "ref_id", name="uq_user_bookmark"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # task | lecture
    ref_id: Mapped[str] = mapped_column(String(64), nullable=False)
    topic_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class ContentItem(Base):
    __tablename__ = "content_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # task | lecture_seg | diagram | static_demo
    family_id: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)
    topic_id: Mapped[str | None] = mapped_column(String(40), index=True, nullable=True)
    skill_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    origin: Mapped[str] = mapped_column(String(32), nullable=False, default="legacy_unknown")
    responsible_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ref_key: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class ContentVersion(Base):
    __tablename__ = "content_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("content_items.id", ondelete="CASCADE"), index=True, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    raw_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="")
    norm_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="")
    generator_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    parameters: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    answer_spec: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    declared_dependencies: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    withdrawn: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class ContentDependency(Base):
    __tablename__ = "content_dependencies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"), index=True, nullable=False)
    component_version_id: Mapped[int] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"), index=True, nullable=False)
    relation: Mapped[str] = mapped_column(String(32), nullable=False, default="embeds")
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class RightsBasis(Base):
    __tablename__ = "rights_bases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    holder: Mapped[str] = mapped_column(String(160), nullable=False, default="unknown")
    agreement_ref: Mapped[str | None] = mapped_column(String(160), nullable=True)
    owner_declaration_ref: Mapped[str | None] = mapped_column(String(160), nullable=True)
    creation_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_commit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evidence_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    human_contribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    third_party_components: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    review_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reviewer_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    evidence_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    territory: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    term_type: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown")  # perpetual | fixed | unknown
    valid_from: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown")
    approved_version_ids: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    scope_meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    reviewed_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class ContentPermission(Base):
    __tablename__ = "content_permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    basis_id: Mapped[int] = mapped_column(ForeignKey("rights_bases.id", ondelete="CASCADE"), index=True, nullable=False)
    version_id: Mapped[int] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"), index=True, nullable=False)
    channel: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    commercial: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    restrictions: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class ContentReview(Base):
    __tablename__ = "content_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")  # draft | reviewed | rejected
    legal_status: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown")
    editorial_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    audio_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    reviewer_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)


class ContentRelease(Base):
    __tablename__ = "content_releases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"), index=True, nullable=False)
    channel: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="blocked")  # blocked | staged | live | withdrawn
    activated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    scope: Mapped[str] = mapped_column(String(32), nullable=False, default="control_test")
    topic_id: Mapped[str | None] = mapped_column(String(40), index=True, nullable=True)
    skill_matrix_version: Mapped[str] = mapped_column(String(32), nullable=False, default="2026-v2")
    issued_task_ids: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    issued_version_ids: Mapped[list[int | None]] = mapped_column(JSON, nullable=False, default=list)
    issued_snapshots: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    expected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=9)
    is_graded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    scoring_revision: Mapped[str] = mapped_column(String(24), nullable=False, default="v2")
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="in_progress")  # in_progress | finished
    result_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    object_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    object_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    old_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class ContentIssueReport(Base):
    __tablename__ = "content_issue_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticket_number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    task_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    lecture_segment_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    content_version_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str] = mapped_column(String(64), nullable=False, default="other")
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="new")  # new | reviewing | resolved | rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class NpdReceipt(Base):
    __tablename__ = "npd_receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    event_key: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    receipt_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_manual_or_partner")  # pending_manual_or_partner | issued | cancelled | corrected | error
    service_name: Mapped[str] = mapped_column(String(255), nullable=False)
    amount_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    refund_amount_rub: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tax_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="npd_422fz")
    partner_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    payment_env: Mapped[str] = mapped_column(String(16), nullable=False, default="demo")  # demo | sandbox | production
    issued_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class OrderRefund(Base):
    __tablename__ = "order_refunds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False)
    event_key: Mapped[str | None] = mapped_column(String(100), unique=True, index=True, nullable=True)
    amount_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="completed")  # requested | approved | completed | rejected
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    payment_env: Mapped[str] = mapped_column(String(16), nullable=False, default="demo")  # demo | sandbox | production
    actor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ParentConsentRequest(Base):
    __tablename__ = "parent_consent_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token: Mapped[str] = mapped_column(String(96), unique=True, index=True, nullable=False)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    parent_email: Mapped[str] = mapped_column(String(255), nullable=False)
    parent_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")  # pending | verified | rejected | revoked | expired
    consent_version: Mapped[str] = mapped_column(String(40), nullable=False, default="draft-2026-03.1")
    declared_by_student: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    authority_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    authority_basis: Mapped[str | None] = mapped_column(String(64), nullable=True)  # parent | guardian | adoptive_parent
    delivery_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="demo_test")  # demo_test | email
    delivery_status: Mapped[str] = mapped_column(String(24), nullable=False, default="demo_link")  # demo_link | sent | failed | not_configured
    email_code_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    parent_action_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    authority_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    authority_verification_method: Mapped[str | None] = mapped_column(String(48), nullable=True)
    is_demo_verification: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class ExternalNpdIncome(Base):
    __tablename__ = "external_npd_incomes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    year: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    amount_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="Доход от иной деятельности на НПД")
    payment_env: Mapped[str] = mapped_column(String(16), nullable=False, default="production")  # demo | sandbox | production
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class PlatformSetting(Base):
    __tablename__ = "platform_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


# Keep Float imported cleanly in case future scoring fields use it
_UNUSED_FLOAT = Float


class LoginFlow(Base):
    """Short-lived browser binding. Only hashes of bearer values are stored."""
    __tablename__ = "login_flows"
    browser: Mapped[str] = mapped_column(String(64), primary_key=True)
    provider: Mapped[str] = mapped_column(String(12))
    state_hash: Mapped[str] = mapped_column(String(64))
    verifier: Mapped[str] = mapped_column(String(100))
    expires: Mapped[datetime] = mapped_column(DateTime, index=True)
    identity: Mapped[str | None] = mapped_column(String(64))


class BetaPasswordReset(Base):
    """Owner-verified, one-use recovery. Never stores the bearer code or password."""
    __tablename__ = 'beta_password_resets'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False)
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'), nullable=False)
    cohort: Mapped[str] = mapped_column(String(12), nullable=False)
    session_version: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DataErasureRequest(Base):
    """Contains a subject id only until application data has been erased."""
    __tablename__ = "data_erasure_requests"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True)
    cohort: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="requested")
    requested_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    backup_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    receipt: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class OperationalCounter(Base):
    """Hourly aggregate health counters; no identity, URL, payload or IP."""
    __tablename__ = "operational_counters"
    hour: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    cohort: Mapped[str] = mapped_column(String(12), primary_key=True)
    requests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    errors_5xx: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    slow_requests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
