from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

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
    age_category: Literal["under_14", "age_14_17", "adult_18_plus"] = "adult_18_plus"
    offer_accepted: bool | None = None
    offer_version: str | None = "draft-2026-03"
    consent_marketing: bool = False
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
    assessment_id: int | None = None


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
    idempotency_key: str | None = Field(default=None, max_length=80)


class RefundRequestIn(BaseModel):
    reason: str = Field(default="Запрос возврата от пользователя", min_length=2, max_length=1000)


class ParentLinkIn(BaseModel):
    invite_code: str = Field(min_length=3, max_length=40)


class AdminGenerateIn(BaseModel):
    subject: Literal["math", "inf"]
    count_per_topic: int = Field(default=3, ge=1, le=30)


class AdminTaskCreateIn(BaseModel):
    topic_id: str
    kim_number: str = "OUT_OF_KIM"
    difficulty: int = Field(default=1, ge=1, le=3)
    statement_md: str
    answer: str
    solution_md: str
    hints: list[str] = Field(default_factory=list)
    origin: str | None = None
    source: str | None = None
    license: str = "unknown"
    answer_type: str | None = None
    answer_spec: dict[str, Any] | None = None
    is_active: bool = False  # Ignored on create: all new manual tasks start as blocked drafts (R01)


class AdminTaskPatchIn(BaseModel):
    is_active: bool | None = None
    source: str | None = None
    origin: str | None = None
    kim_number: str | None = None
    answer_type: str | None = None
    answer_spec: dict[str, Any] | None = None
    hints: list[str] | None = None


class AdminTaskReviewIn(BaseModel):
    subject_status: Literal["draft", "reviewed", "rejected"] = "reviewed"
    editorial_status: Literal["draft", "reviewed", "rejected"] = "reviewed"
    audio_status: Literal["draft", "reviewed", "rejected"] = "draft"
    comment: str | None = None


class AdminTaskRightsIn(BaseModel):
    rights_status: Literal["unknown", "reviewing", "approved", "limited", "rejected", "expired", "revoked"] = "unknown"
    basis_type: str = Field(default="unknown", max_length=40)
    holder: str = Field(default="unknown", max_length=160)
    agreement_ref: str | None = Field(default=None, max_length=160)
    owner_declaration_ref: str | None = Field(default=None, max_length=160)
    creation_date: str | None = Field(default=None, max_length=32)
    source_commit: str | None = Field(default=None, max_length=64)
    evidence_ref: str | None = Field(default=None, max_length=255)
    human_contribution: str | None = Field(default=None, max_length=2000)
    third_party_components: list[str] = Field(default_factory=list)
    review_date: str | None = Field(default=None, max_length=32)
    reviewer_id: str | None = Field(default=None, max_length=120)
    territory: str = Field(default="unknown", max_length=32)
    term_type: Literal["perpetual", "fixed", "unknown"] = "unknown"
    valid_until: str | None = None
    allowed_channels: list[str] = Field(default_factory=list)
    attribution_text: str | None = None
    commercial: bool = False
    commercial_publish_allowed: bool | None = None
    external_ai_allowed: bool = False
    reason: str | None = None


class AdminFamilyApproveIn(BaseModel):
    basis_type: str = Field(default="unknown", max_length=40)
    holder: str = Field(default="unknown", max_length=160)
    agreement_ref: str | None = Field(default=None, max_length=160)
    owner_declaration_ref: str | None = Field(default=None, max_length=160)
    creation_date: str | None = Field(default=None, max_length=32)
    source_commit: str | None = Field(default=None, max_length=64)
    evidence_ref: str | None = Field(default=None, max_length=255)
    human_contribution: str | None = Field(default=None, max_length=2000)
    third_party_components: list[str] = Field(default_factory=list)
    review_date: str | None = Field(default=None, max_length=32)
    reviewer_id: str | None = Field(default=None, max_length=120)
    territory: str = Field(default="RU", max_length=32)
    term_type: Literal["perpetual", "fixed", "unknown"] = "perpetual"
    valid_until: str | None = None
    allowed_channels: list[str] = Field(default_factory=lambda: ["free_practice", "paid_practice", "assessment", "exam", "parent"])
    attribution_text: str | None = None
    commercial_publish_allowed: bool = True
    external_ai_allowed: bool = False
    reason: str | None = None
    # 5 mandatory reviewer checklist confirmations
    checked_template: bool = False
    checked_samples: bool = False
    checked_overlaps: bool = False
    checked_third_party: bool = False
    checked_legal_basis: bool = False


class AdminTaskPublishIn(BaseModel):
    channel: str = "free_practice"
    status: Literal["blocked", "staged", "live"] = "live"
    commercial: bool = True
    reason: str | None = None


class AdminTaskWithdrawIn(BaseModel):
    reason: str = Field(default="Отозвано администратором", min_length=2, max_length=500)
    revoke_rights: bool = False


class AdminTaskReviseKeyIn(BaseModel):
    new_answer: str = Field(min_length=1, max_length=255)
    new_answer_type: str | None = None
    reason: str = Field(min_length=3, max_length=500)


class ContentIssueCreateIn(BaseModel):
    task_id: int | None = None
    lecture_segment_id: str | None = Field(default=None, max_length=64)
    content_version_id: int | None = None
    reason: Literal["wrong_key", "typo", "unclear", "formatting", "rights", "other"] = "other"
    comment: str | None = Field(default=None, max_length=1500)


class ContentIssuePatchIn(BaseModel):
    status: Literal["new", "reviewing", "resolved", "rejected"]


class Part2CheckIn(BaseModel):
    subject: Literal["math", "inf"] = "math"
    kim_number: str = Field(default="13", max_length=16)
    statement: str = Field(default="", max_length=2000)
    solution: str = Field(default="", max_length=4000)
    image_base64: str | None = Field(default=None, max_length=7_500_000)
    max_points: int = Field(default=2, ge=1, le=4)


class NotificationReadIn(BaseModel):
    notification_id: int | None = None


class DiagnosticAnswerIn(BaseModel):
    task_id: int
    answer: str = ""


class DiagnosticSubmitIn(BaseModel):
    exam_type: Literal["ege", "oge"] = "ege"
    target_score: int = Field(default=80, ge=3, le=100)
    hours_per_week: int = Field(default=4, ge=1, le=30)
    answers: list[DiagnosticAnswerIn]


class SprintSubmitIn(BaseModel):
    answers: list[TestAnswerItem]


class BetaFeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    area: str = Field(default="platform", max_length=60)
    message: str = Field(min_length=3, max_length=2000)


class CodeRunIn(BaseModel):
    code: str = Field(..., min_length=1, max_length=4000)
    stdin: str = Field(default="", max_length=1000)


class TtsIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=2500)
    mascot: Literal["pifagor", "bayt"] = "pifagor"
    task_id: int | None = None
    content_version_id: int | None = None
    lecture_segment_id: str | None = Field(default=None, max_length=64)


class RoutePrefsPatchIn(BaseModel):
    enabled: bool | None = None
    intensity: Literal["light", "normal", "intense"] | None = None
    target_score: int | None = Field(default=None, ge=2, le=100)
    exam_date: str | None = None
    pinned_order: list[str] | None = None
    reset_skipped: bool | None = None
    onboarding_done: bool | None = None
    exam_type: Literal["ege", "oge"] | None = None
    subjects: list[Literal["math", "inf"]] | None = None


class RouteSkipIn(BaseModel):
    topic_id: str = Field(..., min_length=1, max_length=60)
    skip: bool = True


class RouteSwapStepIn(BaseModel):
    step_id: str = Field(..., min_length=1, max_length=60)
    topic_id: str = Field(..., min_length=1, max_length=60)


class RouteReorderIn(BaseModel):
    topic_ids: list[str]


class RouteTransitionAdviceIn(BaseModel):
    current_topic_id: str = Field(..., min_length=1, max_length=60)
    next_topic_id: str | None = None


class BookmarkSaveIn(BaseModel):
    kind: Literal["task", "lecture"]
    ref_id: str = Field(..., min_length=1, max_length=64)
    topic_id: str | None = Field(default=None, max_length=40)
    title: str | None = Field(default=None, max_length=200)
    note: str = Field(default="", max_length=2000)


class ChallengeClaimIn(BaseModel):
    code: str = Field(..., min_length=1, max_length=40)
