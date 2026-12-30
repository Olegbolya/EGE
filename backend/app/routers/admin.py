from __future__ import annotations

import logging
import secrets
from datetime import date, datetime, timedelta
from typing import Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.code_sandbox import run_python_sandbox
from app.config import settings
from app.content_governance import (
    OUT_OF_KIM,
    VALID_CHANNELS,
    build_content_inventory,
    compute_norm_hash,
    compute_raw_hash,
    get_allowed_kim_numbers_for_topic,
    infer_answer_type,
    is_valid_agreement_ref,
    is_version_publishable,
    log_audit_event,
    map_legacy_origin,
    normalize_legal_basis_type,
    register_task_governance,
    validate_rights_basis_fields,
    withdraw_version_cascade,
)
from app.database import get_db
from app.generators import generate_batch_for_topic, generate_task
from app.helpers import (
    _add_bonus,
    _answers_match,
    _build_student_summary,
    _compute_topic_progress,
    _create_notification,
    _ensure_smart_notifications,
    _ensure_test_tasks,
    _get_active_subscription,
    _get_quota,
    _new_ticket_number,
    _normalize_token,
    _notify_linked_parents,
    _serialize_order,
    _serialize_subscription,
    _serialize_task_admin,
    _serialize_task_public,
    _serialize_user,
    _touch_streak,
    _unique_code,
    _unlock_achievement,
)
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
    ContentIssueReport,
    ContentItem,
    ContentPermission,
    ContentRelease,
    ContentReview,
    ContentVersion,
    Lead,
    LectureCompletion,
    MockExam,
    Notification,
    Order,
    ParentLink,
    RightsBasis,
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
from app.schemas import (
    AdminBatchRevokeIn,
    AdminFamilyApproveIn,
    AdminFamilyPreviewIn,
    AdminGenerateIn,
    AdminRefundCompleteIn,
    AdminTaskCreateIn,
    AdminTaskPatchIn,
    AdminTaskPublishIn,
    AdminTaskReviewIn,
    AdminTaskReviseKeyIn,
    AdminTaskRightsIn,
    AdminTaskWithdrawIn,
    AttemptIn,
    BetaFeedbackIn,
    CodeRunIn,
    ContentIssuePatchIn,
    DemoLoginIn,
    DiagnosticAnswerIn,
    DiagnosticSubmitIn,
    EventIn,
    ExternalNpdIncomeIn,
    HintIn,
    LeadIn,
    LoginIn,
    MockExamStartIn,
    MockExamSubmitIn,
    NotificationReadIn,
    NpdPauseIn,
    NpdReceiptStatusIn,
    NpdStatusLostIn,
    OrderCreateIn,
    PROMO_CODES,
    ParentLinkIn,
    Part2CheckIn,
    ProfilePatchIn,
    REVIEW_INTERVALS,
    RegisterIn,
    SiteAssistantIn,
    SprintSubmitIn,
    TARIFFS,
    TARIFF_MAP,
    TestAnswerItem,
    TestSubmitIn,
    TtsIn,
    TutorChatIn,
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
from app.tts_service import synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/api/admin/overview")
def admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if settings.BETA_MODE:
        from app.beta import cohort
        ids = select(User.id).where(User.beta_cohort == cohort(), User.role != "admin")
        students = select(User.id).where(User.beta_cohort == cohort(), User.role == "student")
        count = lambda model, *filters: db.scalar(select(func.count(model.id)).where(*filters)) or 0
        return {"users_total": count(User, User.id.in_(ids)), "students_total": count(User, User.id.in_(students)),
                "tasks_total": count(Task), "tasks_active": count(Task, Task.is_active.is_(True)),
                "attempts_total": count(Attempt, Attempt.user_id.in_(students)),
                "tests_total": count(TestSubmission, TestSubmission.user_id.in_(students)),
                "leads_total": count(Lead, Lead.kind == "beta_feedback", Lead.meta["cohort"].as_string() == cohort()),
                "orders_paid": 0, "revenue_rub": 0, "cohort": cohort()}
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


@router.get("/api/admin/tasks")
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


@router.post("/api/admin/tasks/generate")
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
            register_task_governance(db, new_t, actor_id=_admin.id)
            created.append(_serialize_task_admin(new_t))
    db.commit()
    return {"created_count": len(created), "tasks": created}


@router.post("/api/admin/tasks")
def admin_create_task(
    payload: AdminTaskCreateIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    topic = db.get(Topic, payload.topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Тема не найдена.")

    # A04: Validate KIM number against topic's official range or explicit OUT_OF_KIM
    kim_val = (payload.kim_number or OUT_OF_KIM).strip()
    allowed_kims = get_allowed_kim_numbers_for_topic(db, topic.id)
    if kim_val not in allowed_kims:
        kim_val = OUT_OF_KIM

    orig = map_legacy_origin(payload.origin or payload.source or "staff")
    legacy_src = payload.source or payload.origin or orig
    atype = payload.answer_type or infer_answer_type(payload.statement_md, payload.answer)

    # R01: Every manually created task (including ai_draft / ai_assisted) ALWAYS starts as a blocked draft,
    # even if the caller passes is_active=true!
    new_t = Task(
        topic_id=topic.id,
        subject=topic.subject,
        exam_type=topic.exam_type,
        kim_number=kim_val,
        difficulty=payload.difficulty,
        statement_md=payload.statement_md,
        answer=payload.answer,
        solution_md=payload.solution_md,
        hints=payload.hints,
        source=orig,
        legacy_source=legacy_src,
        origin=orig,
        license="unknown",
        rights_status="unknown",
        review_status="draft",
        publish_status="blocked",
        allowed_channels=[],
        answer_type=atype,
        answer_spec=payload.answer_spec,
        territory="unknown",
        term_type="unknown",
        raw_hash=compute_raw_hash(payload.statement_md),
        norm_hash=compute_norm_hash(payload.statement_md),
        responsible_id=_admin.id,
        is_active=False,
    )
    db.add(new_t)
    db.flush()
    register_task_governance(db, new_t, actor_id=_admin.id)
    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="task",
        object_id=new_t.id,
        old_status=None,
        new_status="blocked_draft",
        reason="Создан черновик через админ-панель (автопубликация отключена)",
        meta={"origin": orig, "requested_is_active": bool(payload.is_active)},
    )
    db.commit()
    db.refresh(new_t)
    return {"task": _serialize_task_admin(new_t)}


@router.patch("/api/admin/tasks/{task_id}")
def admin_patch_task(
    task_id: int,
    payload: AdminTaskPatchIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    # A04: General PATCH must NEVER activate/publish a task directly!
    if payload.is_active is True:
        raise HTTPException(
            status_code=400,
            detail="Прямая активация через PATCH запрещена. Используйте этапы /review, /rights и /publish.",
        )
    if payload.is_active is False:
        old = task.publish_status
        task.is_active = False
        if task.publish_status == "live":
            task.publish_status = "blocked"
        log_audit_event(
            db,
            actor_id=_admin.id,
            object_type="task",
            object_id=task.id,
            old_status=old,
            new_status=task.publish_status,
            reason="Деактивировано через PATCH",
        )
    if payload.origin is not None or payload.source is not None:
        raw_src = payload.origin or payload.source
        task.legacy_source = task.legacy_source or task.source
        task.origin = map_legacy_origin(raw_src)
        task.source = task.origin
    if payload.kim_number is not None:
        allowed_kims = get_allowed_kim_numbers_for_topic(db, task.topic_id)
        if payload.kim_number not in allowed_kims:
            raise HTTPException(status_code=400, detail=f"Номер КИМ должен быть из {sorted(allowed_kims)}.")
        task.kim_number = payload.kim_number
    if payload.answer_type is not None:
        task.answer_type = payload.answer_type
    if payload.answer_spec is not None:
        task.answer_spec = payload.answer_spec
    if payload.hints is not None:
        task.hints = payload.hints
    db.commit()
    db.refresh(task)
    return {"task": _serialize_task_admin(task)}


@router.post("/api/admin/tasks/{task_id}/review")
def admin_review_task(
    task_id: int,
    payload: AdminTaskReviewIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    if not task.content_version_id:
        register_task_governance(db, task, actor_id=_admin.id)
    old = f"subj={task.subject_review_status},ed={task.editorial_review_status},aud={task.audio_review_status}"
    task.subject_review_status = payload.subject_status
    task.editorial_review_status = payload.editorial_status
    task.audio_review_status = payload.audio_status
    task.review_status = payload.subject_status
    if payload.subject_status != "reviewed" or payload.editorial_status != "reviewed":
        task.is_active = False
        if task.publish_status == "live":
            task.publish_status = "blocked"
    db.add(ContentReview(
        version_id=task.content_version_id,
        subject_status=payload.subject_status,
        legal_status=task.rights_status,
        editorial_status=payload.editorial_status,
        audio_status=payload.audio_status,
        reviewer_id=_admin.id,
        comment=payload.comment,
    ))
    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="task_review",
        object_id=task.id,
        old_status=old,
        new_status=f"subj={payload.subject_status},ed={payload.editorial_status},aud={payload.audio_status}",
        reason=payload.comment,
    )
    db.commit()
    db.refresh(task)
    return {"task": _serialize_task_admin(task)}


def _record_rights_review(db, task, reviewer_id):
    # A new decision supersedes old channel grants without erasing their history.
    for perm in db.scalars(select(ContentPermission).where(
            ContentPermission.version_id == task.content_version_id, ContentPermission.allowed.is_(True))):
        perm.allowed = False
    db.add(ContentReview(
        version_id=task.content_version_id, reviewer_id=reviewer_id,
        subject_status=task.subject_review_status, editorial_status=task.editorial_review_status,
        audio_status=task.audio_review_status, legal_status=task.rights_status,
    ))


@router.post("/api/admin/tasks/{task_id}/rights")
def admin_rights_task(
    task_id: int,
    payload: AdminTaskRightsIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    if not task.content_version_id:
        register_task_governance(db, task, actor_id=_admin.id)

    norm_basis_type = normalize_legal_basis_type(payload.basis_type)
    if payload.rights_status in ("approved", "limited"):
        ok_basis, reason_basis, norm_basis_type = validate_rights_basis_fields(
            basis_type=payload.basis_type,
            agreement_ref=payload.agreement_ref,
            owner_declaration_ref=payload.owner_declaration_ref,
            creation_date=payload.creation_date,
            source_commit=payload.source_commit,
            evidence_ref=payload.evidence_ref,
            human_contribution=payload.human_contribution,
            review_date=payload.review_date,
            reviewer_id=payload.reviewer_id,
        )
        if not ok_basis:
            raise HTTPException(status_code=400, detail=reason_basis)
        if str(payload.territory or "unknown").strip().lower() == "unknown":
            raise HTTPException(status_code=400, detail="Для approved/limited необходимо указать территорию (например, RU).")
        if payload.term_type == "unknown":
            raise HTTPException(status_code=400, detail="Для approved/limited необходимо указать срок действия прав (perpetual или fixed).")

    valid_until_dt: datetime | None = None
    if payload.valid_until:
        try:
            valid_until_dt = datetime.fromisoformat(payload.valid_until.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            raise HTTPException(status_code=400, detail="Некорректный формат даты valid_until (ISO-8601).")

    channels = [c for c in payload.allowed_channels if c in VALID_CHANNELS]
    is_rights_ok = payload.rights_status in ("approved", "limited")
    req_commercial = (
        payload.commercial_publish_allowed
        if payload.commercial_publish_allowed is not None
        else payload.commercial
    )
    eff_commercial = bool(is_rights_ok and req_commercial)
    eff_external_ai = bool(is_rights_ok and payload.external_ai_allowed and ("external_ai" in channels))

    old = task.rights_status
    task.rights_status = payload.rights_status
    task.territory = payload.territory
    task.term_type = payload.term_type
    task.valid_until = valid_until_dt
    task.allowed_channels = channels
    task.attribution_text = payload.attribution_text
    task.license = norm_basis_type
    task.commercial_publish_allowed = eff_commercial
    task.external_ai_allowed = eff_external_ai

    basis = RightsBasis(
        type=norm_basis_type,
        holder=payload.holder,
        agreement_ref=payload.agreement_ref,
        owner_declaration_ref=payload.owner_declaration_ref,
        creation_date=payload.creation_date,
        source_commit=payload.source_commit,
        evidence_ref=payload.evidence_ref,
        human_contribution=payload.human_contribution,
        third_party_components=list(payload.third_party_components or []),
        review_date=payload.review_date,
        reviewer_id=payload.reviewer_id,
        evidence_hash=compute_raw_hash(
            f"{task.id}:{norm_basis_type}:{payload.holder}:{payload.agreement_ref or ''}:{payload.owner_declaration_ref or ''}:{payload.evidence_ref or ''}"
        ),
        attribution=payload.attribution_text,
        territory=payload.territory,
        term_type=payload.term_type,
        valid_from=None,
        valid_until=valid_until_dt,
        status=payload.rights_status,
        reviewed_by=_admin.id,
        reviewed_at=utcnow(),
        reason=payload.reason,
    )
    db.add(basis)
    db.flush()
    task.rights_basis_id = basis.id
    _record_rights_review(db, task, _admin.id)
    for ch in channels:
        db.add(ContentPermission(
            basis_id=basis.id,
            version_id=task.content_version_id,
            channel=ch,
            commercial=eff_commercial,
            allowed=is_rights_ok,
            restrictions=None,
        ))

    if not is_rights_ok:
        task.is_active = False
        if task.publish_status == "live":
            task.publish_status = "blocked"

    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="task_rights",
        object_id=task.id,
        old_status=old,
        new_status=payload.rights_status,
        reason=payload.reason,
        meta={
            "channels": channels,
            "territory": payload.territory,
            "term_type": payload.term_type,
            "commercial_publish_allowed": eff_commercial,
            "external_ai_allowed": eff_external_ai,
            "rights_basis_id": basis.id,
        },
    )
    db.commit()
    db.refresh(task)
    return {"task": _serialize_task_admin(task)}


@router.post("/api/admin/tasks/{task_id}/publish")
def admin_publish_task(
    task_id: int,
    payload: AdminTaskPublishIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    if payload.channel not in VALID_CHANNELS:
        raise HTTPException(status_code=400, detail="Неизвестный канал публикации.")
    if payload.status == "live":
        if task.content_version_id is None:
            raise HTTPException(status_code=400, detail="У задачи отсутствует зарегистрированная версия контента.")
        ver = db.get(ContentVersion, task.content_version_id)
        ok, reason = is_version_publishable(db, ver, channel=payload.channel, commercial=bool(payload.commercial))
        if not ok:
            raise HTTPException(status_code=400, detail=f"Публикация отклонена: {reason}")
        task.is_active = True
        task.publish_status = "live"
    elif payload.status == "staged":
        task.is_active = True
        task.publish_status = "staged"
    else:
        task.is_active = False
        task.publish_status = payload.status
    if task.content_version_id:
        db.add(ContentRelease(
            version_id=task.content_version_id,
            channel=payload.channel,
            status=payload.status,
            activated_at=utcnow() if payload.status == "live" else None,
            reason=payload.reason,
        ))
    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="task_publish",
        object_id=task.id,
        old_status=None,
        new_status=payload.status,
        reason=payload.reason,
        meta={"channel": payload.channel},
    )
    db.commit()
    db.refresh(task)
    return {"task": _serialize_task_admin(task)}


@router.post("/api/admin/tasks/{task_id}/withdraw")
def admin_withdraw_task(
    task_id: int,
    payload: AdminTaskWithdrawIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    res = {"withdrawn_versions": 0, "withdrawn_tasks": 0}
    if task.content_version_id:
        res = withdraw_version_cascade(
            db,
            task.content_version_id,
            actor_id=_admin.id,
            reason=payload.reason,
            revoke_rights=payload.revoke_rights,
        )
    task.is_active = False
    task.publish_status = "withdrawn"
    if payload.revoke_rights:
        task.rights_status = "revoked"
    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="task",
        object_id=task.id,
        old_status="live",
        new_status="withdrawn",
        reason=payload.reason,
    )
    db.commit()
    db.refresh(task)
    return {"task": _serialize_task_admin(task), "cascade": res}


@router.post("/api/admin/tasks/{task_id}/revise-key")
def admin_revise_task_key(
    task_id: int,
    payload: AdminTaskReviseKeyIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """G09: Revise an answer key with a new ContentVersion and flag affected submissions without silently altering scores."""
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена.")
    old_ans = task.answer
    task.answer = payload.new_answer.strip()
    if payload.new_answer_type:
        task.answer_type = payload.new_answer_type

    new_ver_id: int | None = None
    if task.content_version_id:
        prev_ver = db.get(ContentVersion, task.content_version_id)
        if prev_ver:
            new_ver = ContentVersion(
                item_id=prev_ver.item_id,
                revision=prev_ver.revision + 1,
                payload={
                    **(prev_ver.payload or {}),
                    "answer": task.answer,
                    "answer_type": task.answer_type,
                    "revision_reason": payload.reason,
                },
                raw_hash=task.raw_hash or compute_raw_hash(task.statement_md),
                norm_hash=task.norm_hash or compute_norm_hash(task.statement_md),
                generator_version=prev_ver.generator_version,
                seed=prev_ver.seed,
                parameters=prev_ver.parameters,
                answer_spec=prev_ver.answer_spec,
                withdrawn=False,
            )
            db.add(new_ver)
            db.flush()
            task.content_version_id = new_ver.id
            new_ver_id = new_ver.id

    # Mark affected historical TestSubmissions for transparent review WITHOUT rewriting scores
    flagged_count = 0
    subs = list(db.scalars(select(TestSubmission)))
    for sub in subs:
        details = sub.details or []
        if any(isinstance(d, dict) and d.get("task_id") == task.id for d in details):
            sub.needs_regrade = True
            flagged_count += 1

    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="task_key_revision",
        object_id=task.id,
        old_status=old_ans,
        new_status=task.answer,
        reason=payload.reason,
        meta={"new_version_id": new_ver_id, "flagged_submissions": flagged_count},
    )
    db.commit()
    db.refresh(task)
    return {
        "task": _serialize_task_admin(task),
        "new_version_id": new_ver_id,
        "flagged_submissions": flagged_count,
    }


@router.get("/api/admin/inventory")
def admin_content_inventory(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return build_content_inventory(db)


@router.get("/api/admin/finance/npd-summary")
def admin_npd_finance_summary(
    year: int | None = Query(default=None, ge=2019, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.npd_finance import build_npd_finance_summary

    return build_npd_finance_summary(db, year=year, month=month)


@router.post("/api/admin/finance/external-income")
def admin_add_external_npd_income(
    payload: ExternalNpdIncomeIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.models import ExternalNpdIncome
    from app.npd_finance import build_npd_finance_summary, normalize_payment_env

    eff_env = normalize_payment_env(payload.payment_env, default="production")
    row = ExternalNpdIncome(
        year=payload.year,
        month=payload.month,
        amount_rub=payload.amount_rub,
        description=payload.description.strip(),
        payment_env=eff_env,
        created_by=_admin.id,
    )
    db.add(row)
    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="external_npd_income",
        object_id=f"{payload.year}-{payload.month:02d}",
        old_status=None,
        new_status=str(payload.amount_rub),
        reason=payload.description,
    )
    db.commit()
    db.refresh(row)
    return {
        "ok": True,
        "id": row.id,
        "summary": build_npd_finance_summary(db, year=payload.year),
    }


@router.delete("/api/admin/finance/external-income/{income_id}")
def admin_delete_external_npd_income(
    income_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.models import ExternalNpdIncome
    from app.npd_finance import build_npd_finance_summary

    row = db.get(ExternalNpdIncome, income_id)
    if not row:
        raise HTTPException(status_code=404, detail="Запись внешнего дохода не найдена.")
    yr = row.year
    db.delete(row)
    db.commit()
    return {"ok": True, "summary": build_npd_finance_summary(db, year=yr)}


@router.post("/api/admin/finance/npd-pause")
def admin_set_npd_pause(
    payload: NpdPauseIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.npd_finance import build_npd_finance_summary, set_payments_paused_npd

    res = set_payments_paused_npd(db, payload.paused, actor_id=_admin.id, reason=payload.reason)
    db.commit()
    return {"ok": True, "setting": res, "summary": build_npd_finance_summary(db)}


@router.post("/api/admin/finance/npd-status-lost")
def admin_set_npd_status_lost(
    payload: NpdStatusLostIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.npd_finance import build_npd_finance_summary, set_npd_status_lost

    res = set_npd_status_lost(db, payload.lost, year=payload.year, actor_id=_admin.id, reason=payload.reason)
    db.commit()
    return {"ok": True, "npd_status_lost_info": res, "summary": build_npd_finance_summary(db, year=payload.year)}


@router.post("/api/admin/finance/refunds/{refund_id}/cancel")
def admin_cancel_order_refund(
    refund_id: int,
    payload: AdminBatchRevokeIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.npd_finance import build_npd_finance_summary, cancel_order_refund

    info = cancel_order_refund(db, refund_id, actor_id=_admin.id, reason=payload.reason)
    if not info:
        raise HTTPException(status_code=404, detail="Запись возврата не найдена.")
    db.commit()
    return {"ok": True, **info, "summary": build_npd_finance_summary(db, year=info.get("original_payment_year"), month=info.get("original_payment_month"))}


@router.get("/api/admin/content-migration/audit")
def admin_content_migration_audit(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.content_migration_p33 import audit_database_tasks

    return audit_database_tasks(db)


@router.post("/api/admin/finance/receipts/{receipt_id}/status")
def admin_update_npd_receipt_status(
    receipt_id: int,
    payload: NpdReceiptStatusIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.models import NpdReceipt

    rec = db.get(NpdReceipt, receipt_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Запись чека НПД не найдена.")
    old = rec.status
    rec.status = payload.status
    if payload.receipt_number is not None:
        rec.receipt_number = payload.receipt_number.strip() or None
    if payload.partner_ref is not None:
        rec.partner_ref = payload.partner_ref.strip() or None
    if payload.error_message is not None:
        rec.error_message = payload.error_message.strip() or None
    if payload.status == "issued" and rec.issued_at is None:
        rec.issued_at = utcnow()
    if payload.status == "cancelled" and rec.cancelled_at is None:
        rec.cancelled_at = utcnow()
    order = db.get(Order, rec.order_id)
    if order:
        order.npd_receipt_status = rec.status
    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="npd_receipt",
        object_id=rec.id,
        old_status=old,
        new_status=rec.status,
        reason=payload.error_message or payload.receipt_number,
    )
    db.commit()
    return {"ok": True, "id": rec.id, "status": rec.status, "receipt_number": rec.receipt_number}


@router.post("/api/admin/finance/orders/{order_id}/refund-complete")
def admin_complete_order_refund(
    order_id: int,
    payload: AdminRefundCompleteIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.npd_finance import apply_order_refund, parse_iso_utc_naive

    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден.")
    if order.status != "paid":
        raise HTTPException(status_code=400, detail="Заказ не оплачен.")
    comp_dt = parse_iso_utc_naive(payload.completed_at) if payload.completed_at else None
    info = apply_order_refund(
        db,
        order,
        refund_amount_rub=payload.refund_amount_rub,
        reason=payload.reason,
        actor_id=_admin.id,
        complete_now=True,
        completed_at=comp_dt,
    )
    db.commit()
    db.refresh(order)
    return {"ok": True, "order": _serialize_order(order), **info}


@router.get("/api/admin/families")
def admin_list_families(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.family_review import list_generator_families

    return list_generator_families(db)


@router.get("/api/admin/families/{topic_id}")
def admin_inspect_family(
    topic_id: str,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.family_review import inspect_generator_family

    report = inspect_generator_family(db, topic_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Семейство генератора (тема) не найдено.")
    return report


@router.post("/api/admin/families/{topic_id}/approve-preview")
def admin_approve_family_preview(
    topic_id: str,
    payload: AdminFamilyPreviewIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.family_review import select_scoped_family_tasks

    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Семейство генератора (тема) не найдено.")
    try:
        eligible, excluded = select_scoped_family_tasks(
            db,
            topic_id,
            family_id=payload.family_id,
            template_version=payload.template_version,
            content_version_ids=payload.content_version_ids,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    affected_items = [
        {
            "task_id": t.id,
            "content_version_id": t.content_version_id,
            "family_id": t.family_id,
            "template_version": t.template_version,
            "origin": t.origin,
            "provenance_category": "generator_template",
            "current_rights_status": t.rights_status,
            "new_rights_status": "approved",
            "restrictions": {
                "channels": [c for c in payload.allowed_channels if c in VALID_CHANNELS],
                "commercial_publish_allowed": bool(payload.commercial_publish_allowed),
                "external_ai_allowed": bool(payload.external_ai_allowed and ("external_ai" in payload.allowed_channels)),
            },
        }
        for t in eligible
    ]
    source_templates = sorted({str(t.family_id or "none") for t in eligible})
    return {
        "topic_id": topic_id,
        "scope": {
            "family_id": payload.family_id,
            "template_version": payload.template_version,
            "content_version_ids": payload.content_version_ids,
        },
        "affected_count": len(affected_items),
        "excluded_count": len(excluded),
        "source_templates": source_templates,
        "affected_items": affected_items,
        "excluded_items": excluded,
        "status_changes_summary": {
            "rights_status": {"from": sorted({str(t.rights_status) for t in eligible}), "to": "approved"},
            "subject_review_status": "не изменяется (отдельный этап)",
            "editorial_review_status": "не изменяется (отдельный этап)",
        },
    }


@router.post("/api/admin/families/{topic_id}/approve")
def admin_approve_family(
    topic_id: str,
    payload: AdminFamilyApproveIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.family_review import select_scoped_family_tasks

    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Семейство генератора (тема) не найдено.")

    try:
        tasks, excluded_items = select_scoped_family_tasks(
            db,
            topic_id,
            family_id=payload.family_id,
            template_version=payload.template_version,
            content_version_ids=payload.content_version_ids,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not tasks:
        raise HTTPException(
            status_code=400,
            detail="В указанной области не найдено ни одной допустимой версии задания для пакетного одобрения.",
        )

    checklist_flags = {
        "checked_template": payload.checked_template,
        "checked_samples": payload.checked_samples,
        "checked_overlaps": payload.checked_overlaps,
        "checked_third_party": payload.checked_third_party,
        "checked_legal_basis": payload.checked_legal_basis,
    }
    unchecked = [k for k, v in checklist_flags.items() if not v]
    if unchecked:
        raise HTTPException(
            status_code=400,
            detail=f"Нельзя одобрить семейство до проверки всех компонентов. Не отмечены: {', '.join(unchecked)}.",
        )

    ok_basis, reason_basis, norm_basis_type = validate_rights_basis_fields(
        basis_type=payload.basis_type,
        agreement_ref=payload.agreement_ref,
        owner_declaration_ref=payload.owner_declaration_ref,
        creation_date=payload.creation_date,
        source_commit=payload.source_commit,
        evidence_ref=payload.evidence_ref,
        human_contribution=payload.human_contribution,
        review_date=payload.review_date,
        reviewer_id=payload.reviewer_id,
    )
    if not ok_basis:
        raise HTTPException(status_code=400, detail=reason_basis)

    if str(payload.territory or "unknown").strip().lower() == "unknown":
        raise HTTPException(status_code=400, detail="Для одобрения семейства укажите территорию (например, RU).")
    if payload.term_type == "unknown":
        raise HTTPException(status_code=400, detail="Для одобрения семейства укажите срок действия прав (perpetual или fixed).")

    valid_until_dt: datetime | None = None
    if payload.valid_until:
        try:
            valid_until_dt = datetime.fromisoformat(payload.valid_until.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            raise HTTPException(status_code=400, detail="Некорректный формат даты valid_until (ISO-8601).")

    channels = [c for c in payload.allowed_channels if c in VALID_CHANNELS]
    eff_commercial = bool(payload.commercial_publish_allowed)
    eff_external_ai = bool(payload.external_ai_allowed and ("external_ai" in channels))

    for task in tasks:
        if not task.content_version_id:
            register_task_governance(db, task, actor_id=_admin.id)

    approved_version_ids = sorted({int(t.content_version_id) for t in tasks if t.content_version_id is not None})
    updated_ids = [t.id for t in tasks]
    scope_meta = {
        "topic_id": topic_id,
        "family_id": payload.family_id,
        "template_version": payload.template_version,
        "requested_content_version_ids": payload.content_version_ids,
        "approved_task_ids": updated_ids,
        "approved_version_ids": approved_version_ids,
        "channels": channels,
    }

    basis = RightsBasis(
        type=norm_basis_type,
        holder=payload.holder,
        agreement_ref=payload.agreement_ref,
        owner_declaration_ref=payload.owner_declaration_ref,
        creation_date=payload.creation_date,
        source_commit=payload.source_commit,
        evidence_ref=payload.evidence_ref,
        human_contribution=payload.human_contribution,
        third_party_components=list(payload.third_party_components or []),
        review_date=payload.review_date,
        reviewer_id=payload.reviewer_id,
        evidence_hash=compute_raw_hash(
            f"family:{topic_id}:{payload.family_id or ''}:{payload.template_version or ''}:{','.join(str(v) for v in approved_version_ids)}:{norm_basis_type}:{payload.holder}"
        ),
        attribution=payload.attribution_text,
        territory=payload.territory,
        term_type=payload.term_type,
        valid_from=None,
        valid_until=valid_until_dt,
        status="approved",
        approved_version_ids=approved_version_ids,
        scope_meta=scope_meta,
        reviewed_by=_admin.id,
        reviewed_at=utcnow(),
        reason=payload.reason or f"Пакетное одобрение ограниченной области в {topic_id} ({len(updated_ids)} задач).",
    )
    db.add(basis)
    db.flush()

    for task in tasks:
        task.rights_status = "approved"
        _record_rights_review(db, task, _admin.id)
        task.rights_basis_id = basis.id
        task.license = norm_basis_type
        task.territory = payload.territory
        task.term_type = payload.term_type
        task.valid_until = valid_until_dt
        task.allowed_channels = channels
        task.attribution_text = payload.attribution_text
        task.commercial_publish_allowed = eff_commercial
        task.external_ai_allowed = eff_external_ai
        for ch in channels:
            db.add(ContentPermission(
                basis_id=basis.id,
                version_id=task.content_version_id,
                channel=ch,
                commercial=eff_commercial,
                allowed=True,
                restrictions=None,
            ))

    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="generator_family",
        object_id=topic_id,
        old_status="unverified",
        new_status="approved",
        reason=basis.reason,
        meta={
            "rights_basis_id": basis.id,
            "basis_type": norm_basis_type,
            "scope": scope_meta,
            "updated_tasks_count": len(updated_ids),
            "excluded_count": len(excluded_items),
            "commercial_publish_allowed": eff_commercial,
            "external_ai_allowed": eff_external_ai,
            "checklist": checklist_flags,
        },
    )
    db.commit()
    return {
        "ok": True,
        "topic_id": topic_id,
        "rights_basis_id": basis.id,
        "basis_type": norm_basis_type,
        "scope": scope_meta,
        "updated_tasks_count": len(updated_ids),
        "updated_task_ids": updated_ids,
        "approved_version_ids": approved_version_ids,
        "excluded_count": len(excluded_items),
        "excluded_items": excluded_items,
        "note": "Обновлены ТОЛЬКО задания из явно указанной области проверки (без неизвестных/сторонних/ручных/отозванных версий).",
    }


@router.post("/api/admin/rights-batches/{basis_id}/revoke")
def admin_revoke_rights_batch(
    basis_id: int,
    payload: AdminBatchRevokeIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    basis = db.get(RightsBasis, basis_id)
    if not basis:
        raise HTTPException(status_code=404, detail="Пакет правового основания не найден.")
    old_basis_status = basis.status
    basis.status = "revoked"
    basis.reason = payload.reason

    version_ids = set(int(v) for v in (getattr(basis, "approved_version_ids", None) or []))
    tasks = list(
        db.scalars(
            select(Task).where(
                (Task.rights_basis_id == basis.id)
                | (Task.content_version_id.in_(version_ids) if version_ids else False)
            )
        )
    )
    revoked_task_ids: list[int] = []
    for t in tasks:
        if t.rights_basis_id == basis.id:
            t.rights_status = "revoked"
            t.commercial_publish_allowed = False
            t.external_ai_allowed = False
            t.allowed_channels = []
            revoked_task_ids.append(t.id)

    for perm in db.scalars(select(ContentPermission).where(ContentPermission.basis_id == basis.id)):
        perm.allowed = False

    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="rights_batch",
        object_id=basis.id,
        old_status=old_basis_status,
        new_status="revoked",
        reason=payload.reason,
        meta={"revoked_task_ids": revoked_task_ids, "approved_version_ids": sorted(version_ids)},
    )
    db.commit()
    return {
        "ok": True,
        "basis_id": basis.id,
        "status": "revoked",
        "revoked_tasks_count": len(revoked_task_ids),
        "revoked_task_ids": revoked_task_ids,
    }


@router.get("/api/admin/issues")
def admin_list_issues(
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(ContentIssueReport)
    if settings.BETA_MODE:
        from app.beta import cohort
        stmt = stmt.where(ContentIssueReport.user_id.in_(select(User.id).where(User.beta_cohort == cohort())))
    rows = list(db.scalars(stmt.order_by(desc(ContentIssueReport.id)).limit(limit)))
    return [
        {
            "id": r.id,
            "ticket_number": r.ticket_number,
            "user_id": None if settings.BETA_MODE else r.user_id,
            "task_id": r.task_id,
            "lecture_segment_id": r.lecture_segment_id,
            "content_version_id": r.content_version_id,
            "reason": r.reason,
            "comment": r.comment,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.patch("/api/admin/issues/{issue_id}")
def admin_patch_issue(
    issue_id: int,
    payload: ContentIssuePatchIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    row = db.get(ContentIssueReport, issue_id)
    if not row:
        raise HTTPException(status_code=404, detail="Обращение не найдено.")
    old = row.status
    row.status = payload.status
    row.updated_at = utcnow()
    log_audit_event(
        db,
        actor_id=_admin.id,
        object_type="content_issue",
        object_id=row.id,
        old_status=old,
        new_status=payload.status,
    )
    db.commit()
    return {"id": row.id, "ticket_number": row.ticket_number, "status": row.status}


@router.get("/api/admin/leads")
def admin_list_leads(
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(Lead)
    if settings.BETA_MODE:
        from app.beta import cohort
        stmt = stmt.where(Lead.kind == "beta_feedback", Lead.meta["cohort"].as_string() == cohort())
    leads = list(db.scalars(stmt.order_by(desc(Lead.id)).limit(limit)))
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


@router.get("/api/admin/funnel")
def admin_funnel(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if settings.BETA_MODE:
        from app.beta_analytics import funnel
        return funnel(db)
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


@router.post("/api/feedback")
def submit_beta_feedback(
    payload: BetaFeedbackIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit(f"feedback:{user.id}", 10, 60)
    from app.security import anonymize_text
    from app.lectures import get_lecture
    context = {}
    topic_id = payload.topic_id
    if payload.tutor_message_id is not None:
        # No guessing other pupils' chats and no automatic full-conversation copy.
        message = db.get(TutorMessage, payload.tutor_message_id)
        if not message or message.user_id != user.id or message.role != "assistant":
            raise HTTPException(404, "\u041e\u0442\u0432\u0435\u0442 \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d.")
        if (payload.task_id is not None or payload.segment_id is not None
                or payload.content_version_id is not None
                or (topic_id and topic_id != message.topic_id)):
            raise HTTPException(400, "\u041d\u0435\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u0438\u043c\u044b\u0435 \u043a\u043e\u043d\u0442\u0435\u043a\u0441\u0442\u044b \u043e\u0442\u0437\u044b\u0432\u0430.")
        import hashlib
        topic_id = message.topic_id
        context["tutor_message_id"] = message.id
        context["reply_sha256"] = hashlib.sha256(message.content.encode()).hexdigest()
        # The selected assistant reply is explicitly shared by pressing Send.
        # No user message, previous reply, photo, or student answer is copied.
        context["reported_reply"] = anonymize_text(message.content, extra_names=user.name.split())
        context["report_scope"] = "selected_assistant_reply_only"
    if payload.task_id is not None:
        task = db.get(Task, payload.task_id)
        if not task or (topic_id and task.topic_id != topic_id):
            raise HTTPException(400, "Контекст задания не совпадает.")
        topic_id = task.topic_id
        context["task_id"] = task.id
        context["content_version_id"] = payload.content_version_id or task.content_version_id
        if payload.content_version_id and payload.content_version_id != task.content_version_id:
            from app.models import ContentVersion, ContentItem
            v = db.get(ContentVersion, payload.content_version_id)
            item = db.get(ContentItem, v.item_id) if v else None
            if not item or item.ref_key != f"task:{task.id}":
                raise HTTPException(400, "Версия не принадлежит заданию.")
    if topic_id:
        if not db.get(Topic, topic_id):
            raise HTTPException(400, "Тема не найдена.")
        context["topic_id"] = topic_id
    if payload.segment_id:
        lecture = get_lecture(topic_id) if topic_id else None
        if not any(s.get("id") == payload.segment_id for s in (lecture or {}).get("segments", [])):
            raise HTTPException(400, "Сегмент не принадлежит теме.")
        context["segment_id"] = payload.segment_id
        context["second"] = payload.second
        if payload.content_version_id:
            from app.models import ContentVersion, ContentItem
            version = db.get(ContentVersion, payload.content_version_id)
            item = db.get(ContentItem, version.item_id) if version else None
            if not item or item.ref_key != f"lecture_seg:{payload.segment_id}":
                raise HTTPException(400, "Версия не принадлежит сегменту.")
            context["content_version_id"] = version.id
    from app.routers.public import _read_app_version
    context["app_version"] = _read_app_version()
    lead = Lead(
        ticket_number=_new_ticket_number(),
        kind="beta_feedback",
        name=None if settings.BETA_MODE else user.name,
        email="" if settings.BETA_MODE or user.password_hash == "!social" else user.email,
        topic=f"Бета-отзыв ({payload.area}) · {payload.rating}/5",
        message=anonymize_text(payload.message.strip(), extra_names=user.name.split()) if settings.BETA_MODE else payload.message.strip(),
        meta={"rating": payload.rating, "area": payload.area, "role": user.role, "user_id": user.id, **context,
              "cohort": user.beta_cohort},
        status="new",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"ok": True, "id": lead.id, "ticket_number": lead.ticket_number}
