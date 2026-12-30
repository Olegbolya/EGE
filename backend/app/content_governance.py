from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from datetime import datetime
from typing import Any

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app import student_bank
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

DEFAULT_PREVIEW_CHANNELS: list[str] = [
    "free_practice",
    "assessment",
    "exam",
    "parent",
]

VALID_LEGAL_BASES: frozenset[str] = frozenset({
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
})

_LEGAL_BASIS_ALIAS_MAP: dict[str, str] = {
    "self_created": "self_created",
    "editorial_rework": "editorial_rework",
    "employee_work": "employee_work",
    "staff": "employee_work",
    "commissioned_work": "commissioned_work",
    "contractor": "commissioned_work",
    "licensed_content": "licensed_content",
    "licensed": "licensed_content",
    "ai_assisted": "ai_assisted",
    "unprotected_method": "unprotected_method",
    "public_domain": "public_domain",
    "statutory_exception": "statutory_exception",
    "unknown": "unknown",
}

CONTRACT_BASIS_TYPES: frozenset[str] = frozenset({
    "employee_work",
    "commissioned_work",
    "licensed_content",
})

EVIDENCE_ONLY_BASIS_TYPES: frozenset[str] = frozenset({
    "unprotected_method",
    "public_domain",
    "statutory_exception",
})

# Placeholder references that are NEVER accepted as legal proof of rights
INVALID_AGREEMENT_REFS: frozenset[str] = frozenset({
    "",
    "internal-template-2026",
    "todo",
    "tbd",
    "none",
    "n/a",
    "-",
    "unknown",
})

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


def get_publication_mode() -> str:
    mode = str(getattr(settings, "PUBLICATION_MODE", "development") or "development").strip().lower()
    return "commercial" if mode == "commercial" else "development"


def is_commercial_mode() -> bool:
    return get_publication_mode() == "commercial"


def normalize_legal_basis_type(raw: str | None) -> str:
    k = str(raw or "").strip().lower()
    return _LEGAL_BASIS_ALIAS_MAP.get(k, "unknown")


def is_valid_agreement_ref(ref: str | None) -> bool:
    val = str(ref or "").strip()
    if not val:
        return False
    return val.lower() not in INVALID_AGREEMENT_REFS


def _is_nonempty_evidence(val: str | None) -> bool:
    return is_valid_agreement_ref(val)


def validate_rights_basis_fields(
    *,
    basis_type: str | None,
    agreement_ref: str | None = None,
    owner_declaration_ref: str | None = None,
    creation_date: str | None = None,
    source_commit: str | None = None,
    evidence_ref: str | None = None,
    human_contribution: str | None = None,
    review_date: str | None = None,
    reviewer_id: str | None = None,
) -> tuple[bool, str, str]:
    """Validate legal basis fields without requiring a self-contract for self_created materials."""
    norm_type = normalize_legal_basis_type(basis_type)
    if norm_type == "unknown":
        return False, "Не указано правовое основание (basis_type=unknown).", norm_type
    if norm_type == "self_created":
        missing = [
            label for label, val in (
                ("owner_declaration_ref", owner_declaration_ref),
                ("creation_date", creation_date),
                ("source_commit", source_commit),
                ("evidence_ref", evidence_ref),
                ("human_contribution", human_contribution),
                ("review_date", review_date),
                ("reviewer_id", reviewer_id),
            )
            if not _is_nonempty_evidence(val)
        ]
        if missing:
            return (
                False,
                f"Для основания self_created (без договора с самим собой) необходимо заполнить: {', '.join(missing)}.",
                norm_type,
            )
        return True, "ok", norm_type
    if norm_type == "editorial_rework":
        missing = [
            label for label, val in (
                ("human_contribution", human_contribution),
                ("evidence_ref", evidence_ref),
                ("review_date", review_date),
                ("reviewer_id", reviewer_id),
            )
            if not _is_nonempty_evidence(val)
        ]
        if missing:
            return (
                False,
                f"Для основания editorial_rework (собственная редакционная переработка) необходимо заполнить: {', '.join(missing)}.",
                norm_type,
            )
        return True, "ok", norm_type
    if norm_type in CONTRACT_BASIS_TYPES:
        if not is_valid_agreement_ref(agreement_ref):
            return (
                False,
                f"Для основания {norm_type} требуется действительный номер/ссылка на договор (agreement_ref). Заглушка INTERNAL-TEMPLATE-2026 запрещена.",
                norm_type,
            )
        return True, "ok", norm_type
    if norm_type == "ai_assisted":
        missing = [
            label for label, val in (
                ("human_contribution", human_contribution),
                ("evidence_ref", evidence_ref),
                ("review_date", review_date),
                ("reviewer_id", reviewer_id),
            )
            if not _is_nonempty_evidence(val)
        ]
        if not (_is_nonempty_evidence(owner_declaration_ref) or is_valid_agreement_ref(agreement_ref)):
            missing.append("owner_declaration_ref|agreement_ref")
        if missing:
            return False, f"Для основания ai_assisted необходимо заполнить: {', '.join(missing)}.", norm_type
        return True, "ok", norm_type
    if norm_type in EVIDENCE_ONLY_BASIS_TYPES:
        missing = [
            label for label, val in (
                ("evidence_ref", evidence_ref),
                ("review_date", review_date),
                ("reviewer_id", reviewer_id),
            )
            if not _is_nonempty_evidence(val)
        ]
        if missing:
            return False, f"Для основания {norm_type} необходимо заполнить: {', '.join(missing)}.", norm_type
        return True, "ok", norm_type
    return False, f"Неподдерживаемое правовое основание: {norm_type}.", norm_type


def map_legacy_origin(raw: str | None) -> str:
    k = str(raw or "").strip().lower()
    return _LEGACY_ORIGIN_MAP.get(k, "legacy_unknown")


def origin_display_label(origin: str | None, review_status: str | None = None, rights_status: str | None = None) -> str:
    """Honest user-facing label based on verified status — never auto 'Авторская' or 'approved'."""
    orig = map_legacy_origin(origin)
    if orig == "internal_template":
        if review_status == "reviewed" and rights_status in ("approved", "limited"):
            return "Шаблон команды (проверено)"
        return "Шаблон кода (права не подтверждены)"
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


def compute_structural_family_id(topic_id: str, statement_md: str | None) -> str:
    """Skeleton hash replacing numeric literals with <N> so dynamic variants share one family_id."""
    norm = normalize_statement_text(statement_md).lower()
    skeleton = re.sub(r"-?\d+(?:[.,]\d+)?", "<N>", norm)
    skeleton = re.sub(r"\s+", " ", skeleton).strip()
    digest = hashlib.sha256(skeleton.encode("utf-8")).hexdigest()[:10]
    return f"{topic_id}:{digest}"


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
    if re.fullmatch(r"\d+", ans) and any(marker in stmt for marker in (
        "последовательность цифр без пробелов", "номера верных утверждений без пробелов",
        "введите цифры подряд", "ответ запишите строкой из 5 цифр",
    )):
        return "digit_string"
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
            "сначала",
            "затем",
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


def _missing_declared_dependencies(db: Session, version: ContentVersion) -> list[str]:
    declared = [str(d).strip() for d in (version.declared_dependencies or []) if str(d).strip()]
    if not declared:
        return []
    linked_ids = list(
        db.scalars(
            select(ContentDependency.component_version_id).where(
                ContentDependency.version_id == version.id,
            )
        )
    )
    linked_keys: set[str] = set()
    for cid in linked_ids:
        cver = db.get(ContentVersion, cid)
        if not cver:
            continue
        citem = db.get(ContentItem, cver.item_id)
        if citem and citem.ref_key:
            linked_keys.add(citem.ref_key)
        linked_keys.add(f"version:{cid}")
    missing: list[str] = []
    for ref in declared:
        if ref not in linked_keys:
            missing.append(ref)
    return missing


def _basis_valid(basis: RightsBasis | None, *, region: str, now: datetime) -> tuple[bool, str]:
    if basis is None:
        return False, "Отсутствует основание прав."
    if basis.status not in ("approved", "limited"):
        return False, f"Правовой статус основания: {basis.status}."
    ok_fields, reason_fields, _ = validate_rights_basis_fields(
        basis_type=basis.type,
        agreement_ref=basis.agreement_ref,
        owner_declaration_ref=getattr(basis, "owner_declaration_ref", None),
        creation_date=getattr(basis, "creation_date", None),
        source_commit=getattr(basis, "source_commit", None),
        evidence_ref=getattr(basis, "evidence_ref", None),
        human_contribution=getattr(basis, "human_contribution", None),
        review_date=getattr(basis, "review_date", None),
        reviewer_id=getattr(basis, "reviewer_id", None),
    )
    if not ok_fields:
        return False, reason_fields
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
    """Strict verification gate across rights, subject/editorial/audio reviews, dependencies, and expiry."""
    if version is None:
        return False, "Версия контента не найдена."
    ts = now or utcnow()
    nodes = dependency_closure(db, version.id, include_root=True)
    if not nodes:
        return False, "Пустое замыкание зависимостей."
    for obj in nodes:
        if obj.withdrawn:
            return False, f"Версия #{obj.id} отозвана."
        missing_deps = _missing_declared_dependencies(db, obj)
        if missing_deps:
            return False, f"Версия #{obj.id}: незарегистрированные зависимости: {', '.join(missing_deps)}."

        latest_rev = db.scalar(
            select(ContentReview)
            .where(ContentReview.version_id == obj.id)
            .order_by(desc(ContentReview.id))
            .limit(1)
        )
        if not latest_rev or latest_rev.subject_status != "reviewed":
            return False, f"Версия #{obj.id} не прошла предметную проверку."
        if latest_rev.editorial_status != "reviewed":
            return False, f"Версия #{obj.id} не прошла редакционную проверку."
        if commercial and latest_rev.legal_status not in ("approved", "limited"):
            return False, f"Версия #{obj.id} не прошла правовую проверку."
        if channel == "audio" and latest_rev.audio_status != "reviewed":
            return False, f"Версия #{obj.id} не прошла проверку озвучки."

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


def released(db: Session, version: ContentVersion | None, channel: str) -> bool:
    """Check the latest release at delivery time, independently of admin preflight."""
    if not version:
        return False
    release = db.scalar(select(ContentRelease).where(
        ContentRelease.version_id == version.id, ContentRelease.channel == channel
    ).order_by(ContentRelease.id.desc()).limit(1))
    if (not release or release.status != "live" or release.revoked_at is not None
            or not release.activated_at or release.activated_at > utcnow()):
        return False
    return is_version_publishable(db, version, channel=channel, commercial=True,
                                  attribution_rendered=False)[0]


def lecture_version(db: Session, segment: dict, channel: str) -> ContentVersion | None:
    sid = segment.get("id")
    if not sid:
        return None
    version = db.scalar(select(ContentVersion).join(ContentItem).where(
        ContentItem.ref_key == f"lecture_seg:{sid}", ContentItem.kind == "lecture_seg"
    ).order_by(ContentVersion.revision.desc(), ContentVersion.id.desc()).limit(1))
    # Bind approval to the complete JSON as served, including examples, board and FAQ.
    if not version or version.payload != json.loads(json.dumps(segment)):
        return None
    return version if released(db, version, channel) else None


def _is_version_previewable_dev(db: Session, version: ContentVersion | None) -> tuple[bool, str]:
    """Dev-mode preview check: block withdrawn versions or withdrawn dependencies."""
    if version is None:
        return True, "ok"
    nodes = dependency_closure(db, version.id, include_root=True)
    for obj in nodes:
        if obj.withdrawn:
            return False, f"Версия #{obj.id} отозвана."
        missing_deps = _missing_declared_dependencies(db, obj)
        if missing_deps:
            return False, f"Версия #{obj.id}: незарегистрированные зависимости: {', '.join(missing_deps)}."
    return True, "ok"


def is_task_publishable(
    db: Session,
    task: Task | None,
    *,
    channel: str = "free_practice",
    region: str = "RU",
    commercial: bool | None = None,
    now: datetime | None = None,
    mode: str | None = None,
    _clean_roots: frozenset[int] = frozenset(),
) -> tuple[bool, str]:
    if task is None:
        return False, "Задача не найдена."
    ts = now or utcnow()
    eff_mode = (mode or get_publication_mode()).lower()
    eff_commercial = is_commercial_mode() or eff_mode == "commercial" or bool(commercial)

    if not student_bank.matches(task, channel):
        return False, "Задача не входит в текущий набор для учеников."
    if (task.family_id or "").startswith("check:") and channel not in ("assessment", "exam"):
        return False, "Задача доступна только во время проверки знаний."
    if (task.family_id or "").startswith("skill:") and channel != "free_practice":
        return False, "Упражнение предназначено только для самостоятельной практики."
    if not task.is_active:
        return False, "Задача неактивна."
    if task.publish_status == "withdrawn":
        return False, "Задача отозвана."
    if task.publish_status == "blocked":
        return False, "Статус публикации: blocked."

    # External AI ALWAYS enforces strict rights & explicit flag even in development mode!
    if channel == "external_ai":
        if not task.external_ai_allowed:
            return False, "Передача задачи во внешний ИИ запрещена (external_ai_allowed=false)."
        eff_mode = "commercial"

    strict_required = eff_commercial or (eff_mode == "commercial") or (task.publish_status == "live")

    if strict_required:
        if task.publish_status != "live":
            return False, f"В коммерческом режиме статус должен быть live (сейчас: {task.publish_status})."
        if task.subject_review_status != "reviewed" or task.review_status != "reviewed":
            return False, "Задача не прошла предметную проверку."
        if task.editorial_review_status != "reviewed":
            return False, "Задача не прошла редакционную проверку."
        if channel == "audio" and task.audio_review_status != "reviewed":
            return False, "Задача не прошла проверку озвучки."
        if task.rights_status not in ("approved", "limited"):
            return False, f"Правовой статус: {task.rights_status}."
        if eff_commercial and not task.commercial_publish_allowed:
            return False, "Коммерческая публикация не разрешена (commercial_publish_allowed=false)."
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
            if eff_commercial:
                item = db.get(ContentItem, ver.item_id) if ver else None
                if (not item or item.ref_key != f"task:{task.id}" or not isinstance(ver.payload, dict)
                        or any(ver.payload.get(k) != getattr(task, k)
                               for k in ("statement_md", "answer", "solution_md", "hints", "answer_type"))
                        or not released(db, ver, channel)):
                    return False, "Нет действующего выпуска этой версии задания."
            return is_version_publishable(
                db,
                ver,
                channel=channel,
                region=region,
                commercial=eff_commercial,
                now=ts,
            )
        return False, "У задачи отсутствует зарегистрированная версия контента и основание прав."

    # Development preview mode for staged tasks (never for external_ai / blocked / withdrawn / rejected / expired)
    if task.rights_status in ("rejected", "revoked", "expired"):
        return False, f"Правовой статус блокирует предпросмотр: {task.rights_status}."
    if task.review_status == "rejected" or task.subject_review_status == "rejected" or task.editorial_review_status == "rejected":
        return False, "Задача отклонена на проверке."
    if task.valid_until is not None and task.valid_until <= ts:
        return False, "Срок действия прав истёк."
    if channel == "audio" and task.audio_review_status == "rejected":
        return False, "Озвучка этой задачи отклонена."
    if task.content_version_id is not None and task.content_version_id not in _clean_roots:
        ver = db.get(ContentVersion, task.content_version_id)
        if not ver:
            return False, "Версия упражнения не найдена."
        ok_dev, reason_dev = _is_version_previewable_dev(db, ver)
        if not ok_dev:
            return False, reason_dev
    return True, "ok_dev_preview"


def apply_task_publishable_sql_filter(stmt: Any, now: datetime | None = None, mode: str | None = None, *, channel: str = "free_practice") -> Any:
    """SQL-level governance gate applied BEFORE LIMIT and COUNT."""
    ts = now or utcnow()
    eff_mode = (mode or get_publication_mode()).lower()
    stmt = student_bank.restrict(stmt, channel)
    if eff_mode == "commercial":
        return stmt.where(
            Task.is_active.is_(True),
            Task.publish_status == "live",
            Task.review_status == "reviewed",
            Task.subject_review_status == "reviewed",
            Task.editorial_review_status == "reviewed",
            Task.rights_status.in_(("approved", "limited")),
            Task.commercial_publish_allowed.is_(True),
            Task.territory != "unknown",
            Task.term_type != "unknown",
            or_(
                Task.term_type == "perpetual",
                Task.valid_until.is_not(None) & (Task.valid_until > ts),
            ),
        )
    return stmt.where(
        Task.is_active.is_(True),
        Task.publish_status.in_(("staged", "live")),
        Task.rights_status.not_in(("rejected", "revoked", "expired")),
        Task.review_status != "rejected",
        Task.subject_review_status != "rejected",
        Task.editorial_review_status != "rejected",
        or_(
            Task.valid_until.is_(None),
            Task.valid_until > ts,
        ),
    )


def register_task_governance(
    db: Session,
    task: Task,
    *,
    actor_id: int | None = None,
) -> ContentVersion:
    """Register technical ContentItem/ContentVersion and draft ContentReview WITHOUT auto-approving rights."""
    raw_h = task.raw_hash or compute_raw_hash(task.statement_md)
    norm_h = task.norm_hash or compute_norm_hash(task.statement_md)
    task.raw_hash = raw_h
    task.norm_hash = norm_h
    if not task.answer_type:
        task.answer_type = infer_answer_type(task.statement_md, task.answer)
    if not task.family_id or re.fullmatch(r"[^:]+:d\d+", str(task.family_id)):
        task.family_id = compute_structural_family_id(task.topic_id, task.statement_md)

    ref_key = f"task:{task.id}" if task.id else f"task_tmp:{norm_h[:24]}"
    item = db.scalar(select(ContentItem).where(ContentItem.ref_key == ref_key))
    if not item:
        item = ContentItem(
            kind="task",
            family_id=task.family_id,
            topic_id=task.topic_id,
            skill_id=f"{task.topic_id}:kim-{task.kim_number}",
            origin=task.origin or "legacy_unknown",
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
        declared_dependencies=[],
        withdrawn=False,
    )
    db.add(ver)
    db.flush()
    task.content_version_id = ver.id

    db.add(ContentReview(
        version_id=ver.id,
        subject_status=task.subject_review_status or task.review_status or "draft",
        legal_status=task.rights_status or "unknown",
        editorial_status=task.editorial_review_status or "draft",
        audio_status=task.audio_review_status or "draft",
        reviewer_id=actor_id,
        comment="Зарегистрировано без автоматического подтверждения прав (требуется проверка)",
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
            t.commercial_publish_allowed = False
            t.external_ai_allowed = False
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


def compute_commercial_readiness(db: Session) -> dict[str, Any]:
    """Return honest readiness status based on actual verified rights & reviews."""
    tasks = list(db.scalars(select(Task)))
    total = len(tasks)
    live_tasks = [t for t in tasks if t.publish_status == "live" and t.is_active]
    commercial_ok = [
        t for t in live_tasks
        if t.commercial_publish_allowed and any(
            is_task_publishable(db, t, mode="commercial", channel=channel)[0]
            for channel in (t.allowed_channels or [])
        )
    ]
    unverified_live = [t for t in live_tasks if t not in commercial_ok]
    from app.lectures import LECTURES
    ready = bool(commercial_ok and not unverified_live and all(
        lecture_version(db, seg, "free_practice")
        for lecture in LECTURES.values() for seg in lecture["segments"]
    ))
    return {
        "publication_mode": get_publication_mode(),
        "commercial_ready": ready,
        "tasks_total": total,
        "tasks_live": len(live_tasks),
        "tasks_commercial_verified": len(commercial_ok),
        "tasks_unverified_live": len(unverified_live),
    }


def build_content_inventory(db: Session) -> dict[str, Any]:
    """Zero-PII content inventory report across all 7 separated governance dimensions."""
    tasks = list(db.scalars(select(Task)))
    by_origin: dict[str, int] = {}
    by_publish: dict[str, int] = {}
    by_rights: dict[str, int] = {}
    by_review: dict[str, int] = {}
    by_subject_review: dict[str, int] = {}
    by_editorial_review: dict[str, int] = {}
    by_audio_review: dict[str, int] = {}
    active_count = 0
    inactive_count = 0
    commercial_allowed_count = 0
    external_ai_allowed_count = 0
    norm_answers: dict[str, set[str]] = {}
    per_topic: dict[str, int] = {}

    for t in tasks:
        orig = t.origin or "legacy_unknown"
        pub = t.publish_status or "blocked"
        rig = t.rights_status or "unknown"
        rev = t.review_status or "draft"
        s_rev = t.subject_review_status or "draft"
        e_rev = t.editorial_review_status or "draft"
        a_rev = t.audio_review_status or "draft"
        by_origin[orig] = by_origin.get(orig, 0) + 1
        by_publish[pub] = by_publish.get(pub, 0) + 1
        by_rights[rig] = by_rights.get(rig, 0) + 1
        by_review[rev] = by_review.get(rev, 0) + 1
        by_subject_review[s_rev] = by_subject_review.get(s_rev, 0) + 1
        by_editorial_review[e_rev] = by_editorial_review.get(e_rev, 0) + 1
        by_audio_review[a_rev] = by_audio_review.get(a_rev, 0) + 1
        if t.is_active:
            active_count += 1
        else:
            inactive_count += 1
        if t.commercial_publish_allowed:
            commercial_allowed_count += 1
        if t.external_ai_allowed:
            external_ai_allowed_count += 1
        per_topic[t.topic_id] = per_topic.get(t.topic_id, 0) + 1
        nh = t.norm_hash or compute_norm_hash(t.statement_md)
        norm_answers.setdefault(nh, set()).add(str(t.answer or "").strip())

    conflicting_statements = sum(1 for ans_set in norm_answers.values() if len(ans_set) > 1)
    from app.lectures import LECTURES

    lecture_segments_total = sum(len(lec.get("segments") or []) for lec in LECTURES.values())
    topics_total = db.scalar(select(func.count(Topic.id))) or 0
    readiness = compute_commercial_readiness(db)

    return {
        "publication_mode": readiness["publication_mode"],
        "commercial_ready": readiness["commercial_ready"],
        "tasks_total": len(tasks),
        "tasks_active": active_count,
        "tasks_inactive": inactive_count,
        "topics_total": int(topics_total),
        "lecture_segments_total": lecture_segments_total,
        "commercial_publish_allowed_count": commercial_allowed_count,
        "external_ai_allowed_count": external_ai_allowed_count,
        "by_origin": by_origin,
        "by_publish_status": by_publish,
        "by_rights_status": by_rights,
        "by_review_status": by_review,
        "by_subject_review_status": by_subject_review,
        "by_editorial_review_status": by_editorial_review,
        "by_audio_review_status": by_audio_review,
        "conflicting_duplicate_statements": conflicting_statements,
        "topics_with_tasks": len(per_topic),
        "static_demo_sets": ["EXAMQ", "DIAGQ", "MTASKS", "CTASKS", "SAMPLES"],
    }

def preview_leaf_versions(db: Session, tasks: list[Task]) -> frozenset[int]:
    """Request-scoped fast path ONLY for dependency-free development previews.

    This is not a permission cache. Strict publication still traverses all rights,
    reviews and releases in is_task_publishable; nothing survives this request.
    Missing, withdrawn, declared or linked dependencies are never fast-pathed.
    """
    ids = {task.content_version_id for task in tasks if task.content_version_id}
    if not ids:
        return frozenset()
    leaves = db.execute(select(ContentVersion.id, ContentVersion.declared_dependencies).where(
        ContentVersion.id.in_(ids), ContentVersion.withdrawn.is_(False),
        ~select(ContentDependency.id).where(ContentDependency.version_id == ContentVersion.id).exists(),
    ))
    return frozenset(vid for vid, declared in leaves if not declared)


def available_practice(db, stmt):
    rows = list(db.scalars(stmt))
    roots = preview_leaf_versions(db, rows)
    return [task for task in rows if is_task_publishable(
        db, task, channel="free_practice", _clean_roots=roots)[0]]
