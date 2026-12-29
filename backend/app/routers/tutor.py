from __future__ import annotations

import logging
import secrets
from datetime import date, timedelta
from typing import Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app.code_sandbox import run_python_sandbox
from app.config import settings
from app.content_governance import is_commercial_mode, lecture_version, released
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
from app.schemas import (
    AdminGenerateIn,
    AdminTaskCreateIn,
    AdminTaskPatchIn,
    AttemptIn,
    BetaFeedbackIn,
    CodeRunIn,
    DemoLoginIn,
    DiagnosticAnswerIn,
    DiagnosticSubmitIn,
    EventIn,
    HintIn,
    LeadIn,
    LoginIn,
    MockExamStartIn,
    MockExamSubmitIn,
    NotificationReadIn,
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
from app.tts_service import synthesize_speech, synthesize_speech_with_timings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/api/tutor/history")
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
            if not is_commercial_mode() or not (m.lecture_segment_id or m.task_id or m.cache_hit)
        ],
    }


@router.post("/api/tutor/chat")
def tutor_chat(
    payload: TutorChatIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if settings.BETA_MODE and payload.task_id:
        from app.content_governance import is_task_publishable
        if not is_task_publishable(db, db.get(Task, payload.task_id), channel="free_practice")[0]:
            raise HTTPException(403, "Материал недоступен.")
    if is_commercial_mode() and payload.lecture_segment_id:
        lecture = get_lecture(payload.topic_id) if payload.topic_id else None
        segment = next((s for s in (lecture or {}).get("segments", [])
                        if s.get("id") == payload.lecture_segment_id), None)
        if not segment or not lecture_version(db, segment, "free_practice"):
            raise HTTPException(403, "Этот фрагмент лекции пока недоступен.")
    check_rate_limit(f"tutor_chat:{user.id}", 30, 60)
    sub = _get_active_subscription(db, user.id)
    quota = _get_quota(db, user)
    lite_mode = quota["messages_used"] >= quota["messages_limit"]

    task_statement: str | None = None
    external_ai_allowed = True
    if payload.task_id:
        from app.content_governance import is_task_publishable

        task = db.get(Task, payload.task_id)
        if task:
            ok_ai, _ = is_task_publishable(db, task, channel="external_ai")
            if ok_ai:
                task_statement = task.statement_md
            else:
                external_ai_allowed = False
                task_statement = None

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

    def reserve_beta_chat():
        from app.beta import reserve_calls
        from app.database import SessionLocal
        if payload.lecture_segment_id and not lecture_version(db, segment, "external_ai"):
            return False
        try:
            with SessionLocal() as budget:
                reserve_calls(budget, user, settings.BETA_LLM_MAX_KOPEKS)
            return True
        except HTTPException:
            return False

    result = ask_mascot(
        reserve_beta_chat=reserve_beta_chat if settings.BETA_MODE else None,
        subject=payload.subject,
        message=payload.message,
        topic_id=payload.topic_id,
        task_statement=task_statement,
        lecture_segment_id=payload.lecture_segment_id,
        lite_mode=lite_mode,
        external_ai_allowed=external_ai_allowed,
        user_name=user.name,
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
        "ai_context_restricted": bool(result.get("ai_context_restricted", False)),
        "quota": updated_quota,
    }


@router.post("/api/tutor/check-part2")
def tutor_check_part2(
    payload: Part2CheckIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_rate_limit(f"part2:{user.id}", 15, 60)
    sub = _get_active_subscription(db, user.id)
    free_demo = False
    if settings.BETA_MODE:
        sub = None  # No subscription or paid verification in beta.
    elif sub:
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
        user_name=user.name,
        has_image_or_document=bool(payload.image_base64),
    )

    if not result["blocked_cheatsheet"] and result.get("verification_status") == "verified":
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
        "verification_status": result.get("verification_status", "unavailable"),
        "provider": result["provider"],
        "ocr_provider": ocr_provider,
        "ocr_note": ocr_note,
        "free_demo": free_demo,
        "quota": quota,
    }


@router.post("/api/code/run")
def code_run(
    payload: CodeRunIn,
    _current_user: User = Depends(get_current_user),
):
    check_rate_limit(f"code_run:{_current_user.id}", 30, 60)
    if settings.BETA_MODE and not settings.BETA_LOCAL_TEST:
        import httpx
        try:
            with httpx.Client(timeout=5, trust_env=False) as client:
                result = client.post("http://tools:8001/python", json=payload.model_dump())
                result.raise_for_status()
                return result.json()
        except (httpx.HTTPError, ValueError):
            raise HTTPException(503, "Сервис Python временно недоступен.")
    return run_python_sandbox(payload.code, payload.stdin)


@router.post("/api/tts")
def tts_synthesize(
    payload: TtsIn,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import base64
    import json
    from app.content_governance import is_commercial_mode, is_task_publishable, is_version_publishable
    from app.models import ContentItem, ContentVersion
    from app.tts_service import SPEECHKIT_PROVIDER_TERMS

    if _current_user.role != "admin":
        check_rate_limit(f"tts:{_current_user.id}", 90, 60)

    # Separate SpeechKit synthesis license (terms incl. clause 5.1) from source text rights.
    # SpeechKit permission NEVER authorizes voicing unverified or unregistered source texts.
    text_rights_basis = "dev-unverified-text"
    commercial_mode = is_commercial_mode()
    ver = None

    # R03/R04: Re-check audio channel rights, dependencies, and expiry right before calling TTS provider
    if payload.content_version_id is not None:
        ver = db.get(ContentVersion, payload.content_version_id)
        ok_aud, reason_aud = is_version_publishable(db, ver, channel="audio", commercial=commercial_mode, now=utcnow())
        if not ok_aud:
            raise HTTPException(status_code=403, detail=f"Озвучка недоступна: {reason_aud}")
        text_rights_basis = "verified"
    if payload.task_id is not None:
        task = db.get(Task, payload.task_id)
        ok_aud, reason_aud = is_task_publishable(db, task, channel="audio", commercial=commercial_mode, now=utcnow())
        if not ok_aud:
            raise HTTPException(status_code=403, detail=f"Озвучка недоступна: {reason_aud}")
        if commercial_mode:
            text_rights_basis = "verified"
    if payload.lecture_segment_id:
        item = db.scalar(select(ContentItem).where(ContentItem.ref_key == f"lecture_seg:{payload.lecture_segment_id}"))
        if item:
            ver = db.scalar(
                select(ContentVersion)
                .where(ContentVersion.item_id == item.id)
                .order_by(desc(ContentVersion.revision), desc(ContentVersion.id))
                .limit(1)
            )
            ok_aud, reason_aud = is_version_publishable(db, ver, channel="audio", commercial=commercial_mode, now=utcnow())
            if not ok_aud:
                raise HTTPException(status_code=403, detail=f"Озвучка недоступна: {reason_aud}")
            text_rights_basis = "verified"
        elif commercial_mode:
            raise HTTPException(
                status_code=403,
                detail=(
                    "Озвучка недоступна в коммерческом режиме: текст сегмента лекции не зарегистрирован "
                    "и не подтверждён по правам. Лицензия Yandex SpeechKit (п. 5.1) не заменяет права на исходный текст."
                ),
            )
    elif commercial_mode and payload.content_version_id is None and payload.task_id is None:
        raise HTTPException(
            status_code=403,
            detail=(
                "В коммерческом режиме для озвучки требуется ссылка на подтверждённый материал "
                "(lecture_segment_id, task_id или content_version_id)."
            ),
        )

    if commercial_mode:
        import re
        # A permitted ID must never authorize an arbitrary client-supplied script.
        if not ver or not isinstance(ver.payload, dict) or not released(db, ver, "audio"):
            raise HTTPException(403, "Нет действующего выпуска для озвучки.")
        if payload.content_version_id is not None and payload.content_version_id != ver.id:
            raise HTTPException(403, "Не совпадают версии озвучки.")
        speech = ver.payload.get("speech") or ver.payload.get("text") or ""
        if payload.lecture_segment_id:
            from app.lectures import LECTURES
            segment = next((s for lec in LECTURES.values() for s in lec["segments"]
                            if s.get("id") == payload.lecture_segment_id), None)
            if not segment or lecture_version(db, segment, "free_practice") is None:
                raise HTTPException(403, "Нет действующего выпуска сегмента.")
        expected = " ".join(re.sub(r"<[^>]+>", " ", str(speech)).split())[:1500]
        if not expected or payload.text != expected:
            raise HTTPException(403, "Текст не совпадает с разрешённой версией.")
    from app.beta import reserve_tts
    if settings.BETA_MODE and (not settings.BETA_TTS_ENABLED or settings.BETA_LOCAL_TEST):
        raise HTTPException(503, "Серверная озвучка в бете отключена. Доступен текст лекции.")
    try:
        kwargs = {"before_provider_calls": lambda n: reserve_tts(db, _current_user, n)} if settings.BETA_MODE else {}
        audio, media_type, hit, voice, timings = synthesize_speech_with_timings(payload.text, payload.mascot, **kwargs)
    except (RuntimeError, httpx.HTTPError) as exc:
        logger.warning("TTS unavailable (%s): %s", payload.mascot, exc)
        raise HTTPException(status_code=503, detail="Озвучка временно недоступна.")
    timings_b64 = base64.urlsafe_b64encode(
        json.dumps(timings, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    return Response(
        content=audio,
        media_type=media_type,
        headers={
            "X-TTS-Cache": "HIT" if hit else "MISS",
            "X-TTS-Voice": voice,
            "X-TTS-Timings": timings_b64,
            "X-TTS-Text-Rights-Basis": text_rights_basis,
            "X-TTS-Provider-Terms": str(SPEECHKIT_PROVIDER_TERMS["terms_id"]),
            "Cache-Control": "no-store" if commercial_mode else "private, max-age=86400",
        },
    )
