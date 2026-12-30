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
    email: str = Field(default="", min_length=3, max_length=255)
    contact: str | None = Field(default=None, min_length=3, max_length=120)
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
    role: Literal["student", "parent", "admin"] = "student"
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
    beta_invitation: str | None = Field(default=None, max_length=128)
    referral_code: str | None = None
    diag: dict[str, Any] | None = None


class LoginIn(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=128)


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
    parent_stats_enabled: bool | None = None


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


class MockExamDraftIn(BaseModel):
    answers: list[TestAnswerItem] = Field(default_factory=list, max_length=18)
    expected_revision: int = Field(ge=0)


class MockExamSubmitIn(BaseModel):
    answers: list[TestAnswerItem] = Field(default_factory=list, max_length=18)
    elapsed_sec: int | None = None  # Compatibility only; the server clock is authoritative.
    expected_revision: int | None = Field(default=None, ge=0)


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
    refund_amount_rub: int | None = Field(default=None, ge=1)


class ExternalNpdIncomeIn(BaseModel):
    year: int = Field(ge=2019, le=2100)
    month: int = Field(ge=1, le=12)
    amount_rub: int = Field(ge=1, le=100_000_000)
    description: str = Field(default="Доход от иной деятельности на НПД", min_length=2, max_length=255)
    payment_env: Literal["demo", "sandbox", "production"] = "production"


class NpdPauseIn(BaseModel):
    paused: bool
    reason: str | None = Field(default=None, max_length=500)


class NpdStatusLostIn(BaseModel):
    lost: bool
    year: int | None = Field(default=None, ge=2019, le=2100)
    reason: str = Field(min_length=3, max_length=500)


class NpdReceiptStatusIn(BaseModel):
    status: Literal["pending_manual_or_partner", "issued", "cancelled", "corrected", "error"]
    receipt_number: str | None = Field(default=None, max_length=64)
    partner_ref: str | None = Field(default=None, max_length=120)
    error_message: str | None = Field(default=None, max_length=500)


class NpdPaymentEventIn(BaseModel):
    order_id: int
    event_id: str = Field(min_length=2, max_length=100)
    status: Literal["paid", "refunded", "failed"] = "paid"
    payment_env: Literal["demo", "sandbox", "production"] = "production"
    refund_amount_rub: int | None = Field(default=None, ge=1)
    occurred_at: str | None = None


class AdminRefundCompleteIn(BaseModel):
    refund_amount_rub: int | None = Field(default=None, ge=1)
    reason: str = Field(default="Возврат средств обработан", min_length=2, max_length=500)
    completed_at: str | None = None


class ParentLinkIn(BaseModel):
    invite_code: str = Field(min_length=3, max_length=40)


class ParentConsentRequestIn(BaseModel):
    parent_email: str = Field(min_length=5, max_length=255)
    parent_name: str | None = Field(default=None, max_length=120)
    delivery_mode: Literal["demo_test", "email"] = "demo_test"
    expires_hours: int = Field(default=72, ge=1, le=720)


class ParentEmailVerifyIn(BaseModel):
    verification_code: str = Field(min_length=4, max_length=16)


class ParentConsentConfirmIn(BaseModel):
    email_confirmed: bool = False
    authority_confirmed: bool = False
    authority_basis: Literal["parent", "guardian", "adoptive_parent"] = "parent"
    parent_name: str | None = Field(default=None, max_length=120)
    student_id: int | None = None
    consent_version: str | None = Field(default=None, max_length=40)
    email_verification_code: str | None = Field(default=None, max_length=16)


class ParentConsentRejectIn(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class ParentConsentRevokeIn(BaseModel):
    student_id: int | None = None
    reason: str | None = Field(default=None, max_length=500)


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


class AdminFamilyPreviewIn(BaseModel):
    family_id: str | None = Field(default=None, max_length=80)
    template_version: str | None = Field(default=None, max_length=32)
    content_version_ids: list[int] | None = None
    basis_type: str = Field(default="unknown", max_length=40)
    allowed_channels: list[str] = Field(default_factory=lambda: ["free_practice", "paid_practice", "assessment", "exam", "parent"])
    commercial_publish_allowed: bool = False
    external_ai_allowed: bool = False


class AdminBatchRevokeIn(BaseModel):
    reason: str = Field(default="Отзыв пакета одобрения прав администратором", min_length=3, max_length=500)


class AdminFamilyApproveIn(BaseModel):
    family_id: str | None = Field(default=None, max_length=80)
    template_version: str | None = Field(default=None, max_length=32)
    content_version_ids: list[int] | None = None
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
    from_ocr: bool = False
    ocr_confirmed: bool = False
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
    tutor_message_id: int | None = Field(default=None, ge=1)
    topic_id: str | None = Field(default=None, max_length=40)
    segment_id: str | None = Field(default=None, max_length=64)
    second: float | None = Field(default=None, ge=0, le=86400, allow_inf_nan=False)
    task_id: int | None = Field(default=None, ge=1)
    content_version_id: int | None = Field(default=None, ge=1)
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
    mode: Literal["personal", "free", "custom"] | None = None
    intensity: Literal["light", "normal", "intense"] | None = None
    target_score: int | None = Field(default=None, ge=2, le=100)
    exam_date: str | None = None
    pinned_order: list[str] | None = None
    custom_topics: list[str] | None = None
    deferred_topics: list[str] | None = None
    reset_skipped: bool | None = None
    reset_deferred: bool | None = None
    onboarding_done: bool | None = None
    exam_type: Literal["ege", "oge"] | None = None
    subjects: list[Literal["math", "inf"]] | None = None


class RouteDeferIn(BaseModel):
    topic_id: str = Field(..., min_length=1, max_length=60)
    defer: bool = True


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
