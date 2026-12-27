from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from datetime import datetime
from typing import Any

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    AuditEvent,
    ContentDependency,
    ContentItem,
    ContentPermission,
    ContentRelease,
    ContentReview,
    ContentVersion,
    RightsBasis,
    Task,
    Topic,
    utcnow,
)

VALID_ORIGINS: frozenset[str] = frozenset({
    "internal_template",
    "staff",
    "contractor",
    "licensed",
    "ai_assisted",
    "legacy_unknown",
})

VALID_RIGHTS_STATUSES: frozenset[str] = frozenset({
    "unknown",
    "reviewing",
    "approved",
    "limited",
    "rejected",
    "expired",
    "revoked",
})

VALID_REVIEW_STATUSES: frozenset[str] = frozenset({
    "draft",
    "reviewed",
    "rejected",
})

VALID_PUBLISH_STATUSES: frozenset[str] = frozenset({
    "blocked",
    "staged",
    "live",
    "withdrawn",
})

VALID_CHANNELS: frozenset[str] = frozenset({
    "public_demo",
    "free_practice",
    "paid_practice",
    "assessment",
    "exam",
    "parent",
    "audio",
    "external_ai",
    "download",
})

DEFAULT_INTERNAL_CHANNELS: list[str] = [
    "free_practice",
    "paid_practice",
    "assessment",
    "exam",
    "parent",
    "audio",
    "external_ai",
]

VALID_ANSWER_TYPES: frozenset[str] = frozenset({
    "integer",
    "decimal",
    "exact_fraction",
    "ordered_tuple",
    "ordered_pair",
    "set",
    "digit_string",
    "code",
    "boolean",
    "text",
    "free_response",
})

OUT_OF_KIM = "OUT_OF_KIM"

_LEGACY_ORIGIN_MAP: dict[str, str] = {
    "generated": "internal_template",
    "generator": "internal_template",
    "internal_template": "internal_template",
    "methodist": "staff",
    "staff": "staff",
    "author": "contractor",
    "contractor": "contractor",
    "licensed": "licensed",
    "ai_draft": "ai_assisted",
    "ai_assisted": "ai_assisted",
    "fipi": "legacy_unknown",
    "own": "legacy_unknown",
    "seed": "legacy_unknown",
    "legacy_unknown": "legacy_unknown",
}


def map_legacy_origin(raw: str | None) -> str:
    k = str(raw or "").strip().lower()
    return _LEGACY_ORIGIN_MAP.get(k, "legacy_unknown")


def origin_display_label(origin: str | None, review_status: str | None = None, rights_status: str | None = None) -> str:
    """Honest user-facing label based on verified status — never auto 'Авторская'."""
    orig = map_legacy_origin(origin)
    if orig == "internal_template" and review_status == "reviewed" and rights_status in ("approved", "limited"):
        return "Шаблон команды"
    if orig == "staff" and review_status == "reviewed" and rights_status in ("approved", "limited"):
        return "Редакция «без Шпор»"
    if orig == "contractor" and review_status == "reviewed" and rights_status in ("approved", "limited"):
        return "Внешний автор"
    if orig == "licensed" and rights_status in ("approved", "limited"):
        return "Лицензия"
    if orig == "ai_assisted":
        return "ИИ-черновик (на проверке)" if review_status != "reviewed" else "С участием ИИ · проверено"
    return "На проверке"


def compute_raw_hash(text: str | None) -> str:
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def normalize_statement_text(text: str | None) -> str:
    s = str(text or "")
    s = re.sub(r"```python\s*", " ", s, flags=re.IGNORECASE)
    s = s.replace("```", " ").replace("`", "").replace("**", "")
    return re.sub(r"\s+", " ", s).strip()


def compute_norm_hash(text: str | None) -> str:
    return hashlib.sha256(normalize_statement_text(text).encode("utf-8")).hexdigest()


def compute_segment_hash(seg: dict[str, Any]) -> str:
    payload = json.dumps(seg, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def get_allowed_kim_numbers_for_topic(db: Session, topic_id: str) -> set[str]:
    topic = db.get(Topic, topic_id)
    allowed = {OUT_OF_KIM}
    if not topic or not topic.kim_number:
        return allowed
    raw = str(topic.kim_number).strip()
    allowed.add(raw)
    # Parse ranges like "6–8", "19-21", or comma lists like "14, 15"
    for part in re.split(r"[,;/]+", raw):
        p = part.strip()
        if not p:
            continue
        allowed.add(p)
        m = re.fullmatch(r"(\d+)\s*[–—-]\s*(\d+)", p)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if 0 <= hi - lo <= 30:
                for n in range(lo, hi + 1):
                    allowed.add(str(n))
    return allowed


def infer_answer_type(statement_md: str | None, answer: str | None) -> str:
    ans = str(answer or "").strip().replace("−", "-").replace("–", "-").replace("—", "-")
    stmt = str(statement_md or "").lower()
    if "|" in ans:
        first_alt = ans.split("|", 1)[0].strip()
        return infer_answer_type(statement_md, first_alt)
    if not ans:
        return "text"
    if re.fullmatch(r"0\d+", ans):
        return "digit_string"
    if ans.lower() in ("true", "false"):
        return "boolean"
    if ans.startswith("(") and ans.endswith(")") and ";" in ans:
        return "ordered_tuple"
    if ";" in ans:
        ordered_markers = (
            "в виде x; y",
            "в виде `x; y`",
            "систему уравнений",
            "пару (x",
            "порядке x",
            "координаты",
            "ordered_tuple",
            "введите два числа",
        )
        if any(m in stmt for m in ordered_markers):
            return "ordered_tuple"
        return "set"
    if re.fullmatch(r"-?\d+\s*/\s*-?\d+", ans):
        return "exact_fraction"
    if re.fullmatch(r"-?\d+", ans):
        return "integer"
    if re.fullmatch(r"-?\d+[.,]\d+", ans):
        return "decimal"
    return "text"


def log_audit_event(
    db: Session,
    *,
    actor_id: int | None,
    object_type: str,
    object_id: str | int,
    old_status: str | None = None,
    new_status: str | None = None,
    reason: str | None = None,
    meta: dict[str, Any] | None = None,
) -> AuditEvent:
    ev = AuditEvent(
        actor_id=actor_id,
        object_type=object_type,
        object_id=str(object_id),
        old_status=old_status,
        new_status=new_status,
        reason=reason,
        meta=meta,
    )
    db.add(ev)
    return ev


def validate_no_dependency_cycle(db: Session, version_id: int, component_version_id: int) -> None:
    if version_id == component_version_id:
        raise ValueError("Циклическая зависимость контента: версия не может ссылаться сама на себя.")
    visited: set[int] = set()
    queue: deque[int] = deque([component_version_id])
    while queue:
        cur = queue.popleft()
        if cur == version_id:
            raise ValueError("Обнаружена циклическая зависимость в графе версий контента.")
        if cur in visited:
            continue
        visited.add(cur)
        children = db.scalars(
            select(ContentDependency.component_version_id).where(ContentDependency.version_id == cur)
        ).all()
        for ch in children:
            if ch not in visited:
                queue.append(ch)


def dependency_closure(db: Session, version_id: int, include_root: bool = True) -> list[ContentVersion]:
    result: list[ContentVersion] = []
    seen: set[int] = set()
    queue: deque[int] = deque([version_id])
    while queue:
        cur_id = queue.popleft()
        if cur_id in seen:
            continue
        seen.add(cur_id)
        ver = db.get(ContentVersion, cur_id)
        if not ver:
            continue
        if include_root or cur_id != version_id:
            result.append(ver)
        deps = db.scalars(
            select(ContentDependency.component_version_id).where(
                ContentDependency.version_id == cur_id,
                ContentDependency.required.is_(True),
            )
        ).all()
        for dep_id in deps:
            if dep_id not in seen:
                queue.append(dep_id)
    return result


def _basis_valid(basis: RightsBasis | None, *, region: str, now: datetime) -> tuple[bool, str]:
    if basis is None:
        return False, "Отсутствует основание прав."
    if basis.status not in ("approved", "limited"):
        return False, f"Правовой статус основания: {basis.status}."
    terr = str(basis.territory or "unknown").upper()
    if terr == "UNKNOWN" or terr not in (region.upper(), "WORLD", "RU"):
        return False, f"Территория {terr} не покрывает {region}."
    term_type = str(basis.term_type or "unknown").lower()
    if term_type == "unknown":
        return False, "Срок действия основания не установлен."
    if basis.valid_from is not None and basis.valid_from > now:
        return False, "Основание прав ещё не вступило в силу."
    if term_type != "perpetual":
        if basis.valid_until is None or basis.valid_until <= now:
            return False, "Срок действия прав истёк."
    return True, "ok"


def is_version_publishable(
    db: Session,
    version: ContentVersion | None,
    *,
    channel: str,
    region: str = "RU",
    commercial: bool = False,
    now: datetime | None = None,
    attribution_rendered: bool = True,
) -> tuple[bool, str]:
    if version is None:
        return False, "Версия контента не найдена."
    ts = now or utcnow()
    nodes = dependency_closure(db, version.id, include_root=True)
    if not nodes:
        return False, "Пустое замыкание зависимостей."
    for obj in nodes:
        if obj.withdrawn:
            return False, f"Версия #{obj.id} отозвана."
        latest_rev = db.scalar(
            select(ContentReview)
            .where(ContentReview.version_id == obj.id)
            .order_by(desc(ContentReview.id))
            .limit(1)
        )
        if not latest_rev or latest_rev.subject_status != "reviewed":
            return False, f"Версия #{obj.id} не прошла предметную проверку."

        perms = list(
            db.scalars(
                select(ContentPermission).where(
                    ContentPermission.version_id == obj.id,
                    ContentPermission.channel == channel,
                    ContentPermission.allowed.is_(True),
                )
            )
        )
        if not perms:
            return False, f"Для версии #{obj.id} нет разрешения на канал {channel}."

        matched_ok = False
        last_reason = "Нет действующего основания прав."
        for perm in perms:
            if commercial and not perm.commercial:
                last_reason = "Нет коммерческого разрешения."
                continue
            basis = db.get(RightsBasis, perm.basis_id)
            ok, reason = _basis_valid(basis, region=region, now=ts)
            if not ok:
                last_reason = reason
                continue
            if basis and basis.attribution and not attribution_rendered:
                last_reason = "Не выполнены требования атрибуции."
                continue
            matched_ok = True
            break
        if not matched_ok:
            return False, f"Версия #{obj.id}: {last_reason}"
    return True, "ok"


def is_task_publishable(
    db: Session,
    task: Task | None,
    *,
    channel: str = "free_practice",
    region: str = "RU",
    commercial: bool = False,
    now: datetime | None = None,
) -> tuple[bool, str]:
    if task is None:
        return False, "Задача не найдена."
    ts = now or utcnow()
    if not task.is_active:
        return False, "Задача неактивна."
    if task.publish_status != "live":
        return False, f"Статус публикации: {task.publish_status}."
    if task.review_status != "reviewed":
        return False, "Задача не прошла предметную проверку."
    if task.rights_status not in ("approved", "limited"):
        return False, f"Правовой статус: {task.rights_status}."
    terr = str(task.territory or "unknown").upper()
    if terr == "UNKNOWN" or terr not in (region.upper(), "WORLD", "RU"):
        return False, f"Неподтверждённая территория: {terr}."
    term_type = str(task.term_type or "unknown").lower()
    if term_type == "unknown":
        return False, "Срок действия прав не указан."
    if term_type != "perpetual" and (task.valid_until is None or task.valid_until <= ts):
        return False, "Срок действия прав истёк."
    chans = task.allowed_channels or []
    if channel not in chans:
        return False, f"Канал {channel} не разрешён для этой задачи."
    if task.content_version_id is not None:
        ver = db.get(ContentVersion, task.content_version_id)
        return is_version_publishable(
            db,
            ver,
            channel=channel,
            region=region,
            commercial=commercial,
            now=ts,
        )
    return True, "ok"


def apply_task_publishable_sql_filter(stmt: Any, now: datetime | None = None) -> Any:
    """SQL-level governance gate applied BEFORE LIMIT and COUNT."""
    ts = now or utcnow()
    return stmt.where(
        Task.is_active.is_(True),
        Task.publish_status == "live",
        Task.review_status == "reviewed",
        Task.rights_status.in_(("approved", "limited")),
        Task.territory != "unknown",
        Task.term_type != "unknown",
        or_(
            Task.term_type == "perpetual",
            Task.valid_until.is_not(None) & (Task.valid_until > ts),
        ),
    )


def register_task_governance(
    db: Session,
    task: Task,
    *,
    actor_id: int | None = None,
    approved_internal: bool = False,
) -> ContentVersion:
    """Create ContentItem/ContentVersion (+ Basis/Permissions/Review/Release if approved internal template)."""
    raw_h = task.raw_hash or compute_raw_hash(task.statement_md)
    norm_h = task.norm_hash or compute_norm_hash(task.statement_md)
    task.raw_hash = raw_h
    task.norm_hash = norm_h
    if not task.answer_type:
        task.answer_type = infer_answer_type(task.statement_md, task.answer)
    if not task.family_id:
        task.family_id = f"{task.topic_id}:d{task.difficulty}"

    ref_key = f"task:{task.id}" if task.id else f"task_tmp:{norm_h[:24]}"
    item = db.scalar(select(ContentItem).where(ContentItem.ref_key == ref_key))
    if not item:
        item = ContentItem(
            kind="task",
            family_id=task.family_id,
            topic_id=task.topic_id,
            skill_id=f"{task.topic_id}:kim-{task.kim_number}",
            origin=task.origin or ("internal_template" if approved_internal else "legacy_unknown"),
            responsible_id=actor_id or task.responsible_id,
            ref_key=ref_key,
        )
        db.add(item)
        db.flush()

    ver = ContentVersion(
        item_id=item.id,
        revision=1,
        payload={
            "statement_md": task.statement_md,
            "answer": task.answer,
            "solution_md": task.solution_md,
            "hints": task.hints or [],
            "answer_type": task.answer_type,
        },
        raw_hash=raw_h,
        norm_hash=norm_h,
        generator_version=task.template_version,
        seed=task.seed_value,
        parameters=task.parameters,
        answer_spec=task.answer_spec,
        withdrawn=False,
    )
    db.add(ver)
    db.flush()
    task.content_version_id = ver.id

    if approved_internal:
        task.origin = "internal_template"
        task.source = "internal_template"
        task.license = "internal_template"
        task.rights_status = "approved"
        task.review_status = "reviewed"
        task.publish_status = "live"
        task.territory = "RU"
        task.term_type = "perpetual"
        task.allowed_channels = list(DEFAULT_INTERNAL_CHANNELS)
        task.is_active = True

        basis = RightsBasis(
            type="internal_template",
            holder="Команда «без Шпор»",
            agreement_ref="INTERNAL-TEMPLATE-2026",
            evidence_hash=compute_raw_hash(f"{task.topic_id}:{task.template_version or '2026.2'}"),
            attribution=None,
            territory="RU",
            term_type="perpetual",
            valid_from=None,
            valid_until=None,
            status="approved",
            reviewed_by=actor_id,
            reviewed_at=utcnow(),
            reason="Внутренний параметрический шаблон команды",
        )
        db.add(basis)
        db.flush()
        for ch in DEFAULT_INTERNAL_CHANNELS:
            db.add(ContentPermission(
                basis_id=basis.id,
                version_id=ver.id,
                channel=ch,
                commercial=True,
                allowed=True,
                restrictions=None,
            ))
        db.add(ContentReview(
            version_id=ver.id,
            subject_status="reviewed",
            legal_status="approved",
            editorial_status="reviewed",
            audio_status="reviewed",
            reviewer_id=actor_id,
            comment="Детерминированный внутренний шаблон",
        ))
        db.add(ContentRelease(
            version_id=ver.id,
            channel="free_practice",
            status="live",
            activated_at=utcnow(),
            reason="Автодопуск внутреннего проверенного шаблона",
        ))
    else:
        db.add(ContentReview(
            version_id=ver.id,
            subject_status=task.review_status or "draft",
            legal_status=task.rights_status or "unknown",
            editorial_status="draft",
            audio_status="draft",
            reviewer_id=actor_id,
            comment="Черновик ожидает предметной и правовой проверки",
        ))
    return ver


def withdraw_version_cascade(
    db: Session,
    version_id: int,
    *,
    actor_id: int | None = None,
    reason: str = "Отозвано администратором",
    revoke_rights: bool = False,
) -> dict[str, Any]:
    """Withdraw a content version, dependent releases, and linked tasks (R03/R05)."""
    now = utcnow()
    ver = db.get(ContentVersion, version_id)
    if not ver:
        return {"withdrawn_versions": 0, "withdrawn_tasks": 0}
    old_status = "withdrawn" if ver.withdrawn else "active"
    ver.withdrawn = True

    rels = list(db.scalars(select(ContentRelease).where(ContentRelease.version_id == version_id)))
    for rel in rels:
        rel.status = "withdrawn"
        rel.revoked_at = now
        rel.reason = reason

    if revoke_rights:
        perms = list(db.scalars(select(ContentPermission).where(ContentPermission.version_id == version_id)))
        basis_ids = {p.basis_id for p in perms}
        for bid in basis_ids:
            b = db.get(RightsBasis, bid)
            if b:
                b.status = "revoked"
                b.reason = reason

    # Cascade to tasks directly referencing this version or depending on it
    affected_version_ids: set[int] = {version_id}
    queue: deque[int] = deque([version_id])
    while queue:
        cur = queue.popleft()
        parents = db.scalars(
            select(ContentDependency.version_id).where(ContentDependency.component_version_id == cur)
        ).all()
        for pid in parents:
            if pid not in affected_version_ids:
                affected_version_ids.add(pid)
                queue.append(pid)

    withdrawn_tasks = 0
    for vid in affected_version_ids:
        linked_tasks = list(db.scalars(select(Task).where(Task.content_version_id == vid)))
        for t in linked_tasks:
            t.is_active = False
            t.publish_status = "withdrawn"
            if revoke_rights:
                t.rights_status = "revoked"
            withdrawn_tasks += 1
        if vid != version_id:
            p_rels = list(db.scalars(select(ContentRelease).where(ContentRelease.version_id == vid)))
            for pr in p_rels:
                pr.status = "withdrawn"
                pr.revoked_at = now
                pr.reason = f"Зависимая версия #{version_id} отозвана: {reason}"

    log_audit_event(
        db,
        actor_id=actor_id,
        object_type="content_version",
        object_id=version_id,
        old_status=old_status,
        new_status="withdrawn",
        reason=reason,
        meta={"affected_versions": sorted(affected_version_ids), "withdrawn_tasks": withdrawn_tasks},
    )
    return {
        "withdrawn_versions": len(affected_version_ids),
        "withdrawn_tasks": withdrawn_tasks,
        "affected_version_ids": sorted(affected_version_ids),
    }


def is_family_withdrawn(db: Session, topic_id: str, family_id: str | None = None) -> bool:
    """Return True if any task or content version in this topic/family was explicitly withdrawn (R05)."""
    stmt = select(Task.id).where(Task.topic_id == topic_id, Task.publish_status == "withdrawn")
    if family_id:
        stmt = stmt.where(Task.family_id == family_id)
    if db.scalar(stmt.limit(1)) is not None:
        return True
    item_stmt = (
        select(ContentVersion.id)
        .join(ContentItem, ContentVersion.item_id == ContentItem.id)
        .where(ContentItem.topic_id == topic_id, ContentVersion.withdrawn.is_(True))
    )
    if family_id:
        item_stmt = item_stmt.where(ContentItem.family_id == family_id)
    return db.scalar(item_stmt.limit(1)) is not None


def build_content_inventory(db: Session) -> dict[str, Any]:
    """Zero-PII content inventory report (Section 2.5)."""
    tasks = list(db.scalars(select(Task)))
    by_origin: dict[str, int] = {}
    by_publish: dict[str, int] = {}
    by_rights: dict[str, int] = {}
    by_review: dict[str, int] = {}
    active_count = 0
    inactive_count = 0
    norm_answers: dict[str, set[str]] = {}
    per_topic: dict[str, int] = {}

    for t in tasks:
        orig = t.origin or "legacy_unknown"
        pub = t.publish_status or "blocked"
        rig = t.rights_status or "unknown"
        rev = t.review_status or "draft"
        by_origin[orig] = by_origin.get(orig, 0) + 1
        by_publish[pub] = by_publish.get(pub, 0) + 1
        by_rights[rig] = by_rights.get(rig, 0) + 1
        by_review[rev] = by_review.get(rev, 0) + 1
        if t.is_active:
            active_count += 1
        else:
            inactive_count += 1
        per_topic[t.topic_id] = per_topic.get(t.topic_id, 0) + 1
        nh = t.norm_hash or compute_norm_hash(t.statement_md)
        norm_answers.setdefault(nh, set()).add(str(t.answer or "").strip())

    conflicting_statements = sum(1 for ans_set in norm_answers.values() if len(ans_set) > 1)
    from app.lectures import LECTURES

    lecture_segments_total = sum(len(lec.get("segments") or []) for lec in LECTURES.values())
    topics_total = db.scalar(select(func.count(Topic.id))) or 0

    return {
        "tasks_total": len(tasks),
        "tasks_active": active_count,
        "tasks_inactive": inactive_count,
        "topics_total": int(topics_total),
        "lecture_segments_total": lecture_segments_total,
        "by_origin": by_origin,
        "by_publish_status": by_publish,
        "by_rights_status": by_rights,
        "by_review_status": by_review,
        "conflicting_duplicate_statements": conflicting_statements,
        "topics_with_tasks": len(per_topic),
        "static_demo_sets": ["EXAMQ", "DIAGQ", "MTASKS", "CTASKS", "SAMPLES"],
    }
