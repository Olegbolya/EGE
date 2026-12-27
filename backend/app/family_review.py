from __future__ import annotations

import inspect
import re
import subprocess
from pathlib import Path
from typing import Any, Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.content_governance import (
    VALID_LEGAL_BASES,
    compute_norm_hash,
    compute_structural_family_id,
    normalize_legal_basis_type,
)
from app.generators import _gen_inf1, _gen_inf2, _gen_math1, _gen_math2, generate_task
from app.lectures import get_lecture
from app.models import RightsBasis, Task, Topic

REPO_ROOT = Path(__file__).resolve().parents[2]

APPROVAL_CHECKLIST_ITEMS: list[dict[str, str]] = [
    {"key": "checked_template", "label": "Исходный текстовый шаблон и функции генератора проверены"},
    {"key": "checked_samples", "label": "10 примеров генерации, ответы и решения проверены"},
    {"key": "checked_overlaps", "label": "Возможные совпадения с лекциями и дублями банка проверены"},
    {"key": "checked_third_party", "label": "Используемые сторонние материалы/зависимости зафиксированы"},
    {"key": "checked_legal_basis", "label": "Правовое основание и подтверждающие поля заполнены без вымысла"},
]

_PLOT_VARIANT_PATTERN = re.compile(
    r"""rng\.choice\(\s*\[([^\]]{1,240})\]\s*\)|["'](ask_mode|variant|mode|plot|scenario)["']"""
)


def _resolve_primary_generator(topic_id: str) -> tuple[Callable[..., Any] | None, str]:
    builtin: dict[str, Callable[..., Any]] = {
        "math-1": _gen_math1,
        "math-2": _gen_math2,
        "inf-1": _gen_inf1,
        "inf-2": _gen_inf2,
    }
    if topic_id in builtin:
        return builtin[topic_id], "primary"

    from app.generators_extra import EXTRA_GENERATORS
    from app.generators_kim32 import KIM32_GENERATORS
    from app.generators_kim40 import KIM40_GENERATORS
    from app.generators_kim44 import KIM44_GENERATORS
    from app.generators_kim48 import KIM48_GENERATORS
    from app.generators_kim52 import KIM52_GENERATORS
    from app.generators_more import MORE_GENERATORS

    for mapping in (
        EXTRA_GENERATORS,
        MORE_GENERATORS,
        KIM32_GENERATORS,
        KIM40_GENERATORS,
        KIM44_GENERATORS,
        KIM48_GENERATORS,
        KIM52_GENERATORS,
    ):
        fn = mapping.get(topic_id)
        if fn is not None:
            return fn, "primary"
    return None, "missing"


def _relative_file(fn: Callable[..., Any] | None) -> str:
    if fn is None:
        return "unknown"
    try:
        fp = Path(inspect.getsourcefile(fn) or "").resolve()
        try:
            return fp.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            return fp.name
    except (TypeError, OSError):
        return "unknown"


def _safe_source(fn: Callable[..., Any] | None) -> str:
    if fn is None:
        return ""
    try:
        return inspect.getsource(fn)
    except (TypeError, OSError):
        return ""


def _extract_plot_variants(source_code: str, samples: list[dict[str, Any]]) -> list[str]:
    variants: list[str] = []
    seen: set[str] = set()
    for match in _PLOT_VARIANT_PATTERN.finditer(source_code):
        raw = match.group(1) or match.group(2) or ""
        cleaned = re.sub(r"\s+", " ", raw).strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            variants.append(cleaned)
    # Also surface distinct structural skeletons observed across the 10 deterministic samples
    for s in samples:
        fid = str(s.get("family_id") or "")
        if fid and f"skeleton:{fid}" not in seen:
            seen.add(f"skeleton:{fid}")
            variants.append(f"Структурный шаблон {fid} (сложность {s.get('difficulty')})")
    return variants


def _git_change_history(rel_path: str) -> list[dict[str, str]]:
    if not rel_path or rel_path == "unknown":
        return []
    if not (REPO_ROOT / ".git").exists():
        return [{
            "commit": "unavailable",
            "date": "",
            "author": "",
            "subject": "История Git недоступна в runtime-контейнере (см. репозиторий GitHub).",
        }]
    try:
        proc = subprocess.run(
            ["git", "log", "-n", "8", "--pretty=format:%h|%ad|%an|%s", "--date=short", "--", rel_path],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return []
        history: list[dict[str, str]] = []
        for line in proc.stdout.splitlines():
            parts = line.split("|", 3)
            if len(parts) == 4:
                history.append({
                    "commit": parts[0],
                    "date": parts[1],
                    "author": parts[2],
                    "subject": parts[3],
                })
        return history
    except Exception:
        return []


def _summarize_topic_tasks(db: Session, topic_id: str) -> dict[str, Any]:
    tasks = list(db.scalars(select(Task).where(Task.topic_id == topic_id)))
    total = len(tasks)
    active = sum(1 for t in tasks if t.is_active)
    withdrawn = sum(1 for t in tasks if t.publish_status == "withdrawn")
    live = sum(1 for t in tasks if t.publish_status == "live" and t.is_active)
    staged = sum(1 for t in tasks if t.publish_status == "staged")
    blocked = sum(1 for t in tasks if t.publish_status == "blocked")
    commercial_allowed = sum(1 for t in tasks if t.commercial_publish_allowed)
    external_ai_allowed = sum(1 for t in tasks if t.external_ai_allowed)
    by_rights: dict[str, int] = {}
    basis_ids: set[int] = set()
    for t in tasks:
        rs = t.rights_status or "unknown"
        by_rights[rs] = by_rights.get(rs, 0) + 1
        if t.rights_basis_id:
            basis_ids.add(t.rights_basis_id)

    latest_basis = None
    if basis_ids:
        b = db.get(RightsBasis, max(basis_ids))
        if b:
            latest_basis = {
                "id": b.id,
                "type": normalize_legal_basis_type(b.type),
                "holder": b.holder,
                "status": b.status,
                "agreement_ref": b.agreement_ref,
                "owner_declaration_ref": b.owner_declaration_ref,
                "creation_date": b.creation_date,
                "source_commit": b.source_commit,
                "evidence_ref": b.evidence_ref,
                "human_contribution": b.human_contribution,
                "third_party_components": b.third_party_components or [],
                "review_date": b.review_date,
                "reviewer_id": b.reviewer_id,
                "territory": b.territory,
                "term_type": b.term_type,
                "reviewed_at": b.reviewed_at.isoformat() if b.reviewed_at else None,
            }

    return {
        "tasks_total": total,
        "tasks_active": active,
        "tasks_withdrawn": withdrawn,
        "tasks_live": live,
        "tasks_staged": staged,
        "tasks_blocked": blocked,
        "commercial_allowed_count": commercial_allowed,
        "external_ai_allowed_count": external_ai_allowed,
        "by_rights_status": by_rights,
        "legal_basis": latest_basis,
        "commercial_status": (
            "verified"
            if (total - withdrawn > 0 and commercial_allowed == (total - withdrawn) and by_rights.get("approved", 0) + by_rights.get("limited", 0) >= (total - withdrawn))
            else "partial"
            if commercial_allowed > 0
            else "unverified"
        ),
    }


_ELIGIBLE_GENERATOR_ORIGINS = frozenset({
    "internal_template",
    "generator",
    "generated",
    "own_generator",
    "own",
})
_EXCLUDED_ORIGINS = frozenset({
    "legacy_unknown",
    "third_party",
    "unknown",
    "ai_draft",
    "ai_assisted",
    "staff",
    "manual",
})


def select_scoped_family_tasks(
    db: Session,
    topic_id: str,
    *,
    family_id: str | None = None,
    template_version: str | None = None,
    content_version_ids: list[int] | None = None,
) -> tuple[list[Task], list[dict[str, Any]]]:
    """Select ONLY explicitly scoped generator-originated tasks inside topic_id.

    Hard exclusions (NEVER approved by batch family approval):
    - withdrawn tasks
    - unknown / legacy_unknown / third_party / manual / staff / ai_draft origins
    - tasks outside requested family_id, template_version, or content_version_ids
    """
    fam_norm = (family_id or "").strip() or None
    tv_norm = (template_version or "").strip() or None
    ver_set = {int(v) for v in (content_version_ids or []) if v is not None} if content_version_ids is not None else None

    if not fam_norm and not tv_norm and not ver_set:
        raise ValueError(
            "Запрещено массовое одобрение всей темы по topic_id. "
            "Укажите явную область: family_id, template_version или непустой список content_version_ids."
        )

    tasks = list(db.scalars(select(Task).where(Task.topic_id == topic_id).order_by(Task.id)))
    eligible: list[Task] = []
    excluded: list[dict[str, Any]] = []
    for t in tasks:
        orig = str(t.origin or "legacy_unknown").strip().lower()
        src = str(t.source or "unknown").strip().lower()
        reason: str | None = None
        if t.publish_status == "withdrawn":
            reason = "withdrawn"
        elif orig in _EXCLUDED_ORIGINS or src in _EXCLUDED_ORIGINS:
            reason = f"excluded_origin:{orig or src}"
        elif orig not in _ELIGIBLE_GENERATOR_ORIGINS and src not in _ELIGIBLE_GENERATOR_ORIGINS:
            reason = f"non_generator_origin:{orig or src}"
        elif fam_norm is not None and (t.family_id or "") != fam_norm:
            reason = "different_family_id"
        elif tv_norm is not None and (t.template_version or "") != tv_norm:
            reason = "different_template_version"
        elif ver_set is not None and (t.content_version_id is None or int(t.content_version_id) not in ver_set):
            reason = "version_not_in_selected_scope"

        if reason is not None:
            excluded.append({
                "task_id": t.id,
                "content_version_id": t.content_version_id,
                "family_id": t.family_id,
                "template_version": t.template_version,
                "origin": orig,
                "source": src,
                "rights_status": t.rights_status,
                "publish_status": t.publish_status,
                "exclusion_reason": reason,
            })
        else:
            eligible.append(t)

    return eligible, excluded


def build_subfamilies_breakdown(db: Session, topic_id: str) -> list[dict[str, Any]]:
    tasks = list(db.scalars(select(Task).where(Task.topic_id == topic_id).order_by(Task.id)))
    groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    for t in tasks:
        key = (
            str(t.family_id or "none"),
            str(t.template_version or "none"),
            str(t.origin or "legacy_unknown"),
        )
        grp = groups.setdefault(key, {
            "family_id": key[0] if key[0] != "none" else None,
            "template_version": key[1] if key[1] != "none" else None,
            "origin": key[2],
            "tasks_count": 0,
            "active_count": 0,
            "withdrawn_count": 0,
            "task_ids": [],
            "content_version_ids": [],
            "rights_statuses": {},
        })
        grp["tasks_count"] += 1
        if t.is_active and t.publish_status != "withdrawn":
            grp["active_count"] += 1
        if t.publish_status == "withdrawn":
            grp["withdrawn_count"] += 1
        grp["task_ids"].append(t.id)
        if t.content_version_id is not None:
            grp["content_version_ids"].append(t.content_version_id)
        rs = t.rights_status or "unknown"
        grp["rights_statuses"][rs] = grp["rights_statuses"].get(rs, 0) + 1
    return sorted(groups.values(), key=lambda x: (str(x["family_id"]), str(x["template_version"]), x["origin"]))


def list_generator_families(db: Session) -> dict[str, Any]:
    """Return summary across all 52 topic generator families for batch legal review."""
    topics = list(db.scalars(select(Topic).order_by(Topic.exam_type, Topic.subject, Topic.order_index)))
    items: list[dict[str, Any]] = []
    for topic in topics:
        fn, _ = _resolve_primary_generator(topic.id)
        rel_file = _relative_file(fn)
        stats = _summarize_topic_tasks(db, topic.id)
        items.append({
            "topic_id": topic.id,
            "title": topic.title,
            "subject": topic.subject,
            "exam_type": topic.exam_type,
            "kim_number": topic.kim_number,
            "generator_file": rel_file,
            "generator_function": fn.__name__ if fn else None,
            "legal_basis_type": stats["legal_basis"]["type"] if stats["legal_basis"] else "unknown",
            **stats,
        })
    return {
        "total_families": len(items),
        "valid_legal_bases": sorted(VALID_LEGAL_BASES),
        "approval_checklist_required": APPROVAL_CHECKLIST_ITEMS,
        "families": items,
    }


def inspect_generator_family(db: Session, topic_id: str) -> dict[str, Any] | None:
    """Inspect all 10 required legal-review components for a single topic generator family."""
    topic = db.get(Topic, topic_id)
    if not topic:
        return None

    from app.generators_subfamilies import CONTROL_EXTRA_FAMILIES, SUBFAMILY_GENERATORS

    fn, _ = _resolve_primary_generator(topic_id)
    rel_file = _relative_file(fn)
    primary_source = _safe_source(fn)

    sub_entries: list[dict[str, str]] = []
    combined_sources = [primary_source]
    for diff in (1, 2, 3):
        sfn = SUBFAMILY_GENERATORS.get((topic_id, diff))
        if sfn is not None:
            sub_entries.append({
                "kind": "secondary_subfamily",
                "difficulty": str(diff),
                "file": _relative_file(sfn),
                "function": sfn.__name__,
            })
            combined_sources.append(_safe_source(sfn))
        cfn = CONTROL_EXTRA_FAMILIES.get((topic_id, diff))
        if cfn is not None:
            sub_entries.append({
                "kind": "control_tertiary_family",
                "difficulty": str(diff),
                "file": _relative_file(cfn),
                "function": cfn.__name__,
            })
            combined_sources.append(_safe_source(cfn))

    # Generate 10 deterministic sample variants spanning difficulties 1, 2, 3
    plan_diffs = [1, 1, 1, 1, 2, 2, 2, 3, 3, 3]
    samples: list[dict[str, Any]] = []
    sample_norms: dict[str, int] = {}
    for idx, diff in enumerate(plan_diffs, start=1):
        seed = 20260300 + idx * 17 + sum(ord(ch) for ch in topic_id)
        item = generate_task(topic_id, diff, seed=seed)
        stmt = str(item.get("statement_md") or "")
        nh = compute_norm_hash(stmt)
        fid = item.get("family_id") or compute_structural_family_id(topic_id, stmt)
        sample_norms[nh] = sample_norms.get(nh, 0) + 1
        samples.append({
            "index": idx,
            "seed": seed,
            "difficulty": diff,
            "kim_number": item.get("kim_number"),
            "family_id": fid,
            "statement_md": stmt,
            "answer": item.get("answer"),
            "answer_type": item.get("answer_type"),
            "solution_md": item.get("solution_md"),
            "hints": item.get("hints") or [],
            "norm_hash": nh[:16],
        })

    # Potential overlaps: lecture worked examples + DB duplicate norm hashes + sample collisions
    tasks = list(db.scalars(select(Task).where(Task.topic_id == topic_id)))
    db_norm_counts: dict[str, int] = {}
    db_family_counts: dict[str, int] = {}
    for t in tasks:
        nh = t.norm_hash or compute_norm_hash(t.statement_md)
        db_norm_counts[nh] = db_norm_counts.get(nh, 0) + 1
        fid = t.family_id or compute_structural_family_id(topic_id, t.statement_md)
        db_family_counts[fid] = db_family_counts.get(fid, 0) + 1

    lecture = get_lecture(topic_id)
    lecture_seg_families: set[str] = set()
    lecture_segments_count = 0
    if lecture and isinstance(lecture.get("segments"), list):
        lecture_segments_count = len(lecture["segments"])
        for seg in lecture["segments"]:
            if not isinstance(seg, dict):
                continue
            for key in ("worked_example", "example", "board"):
                val = seg.get(key)
                if isinstance(val, str) and val.strip():
                    lecture_seg_families.add(compute_structural_family_id(topic_id, val))
                elif isinstance(val, dict):
                    prompt = val.get("prompt") or val.get("statement") or ""
                    if prompt:
                        lecture_seg_families.add(compute_structural_family_id(topic_id, str(prompt)))

    sample_lecture_overlaps = [
        s["index"] for s in samples if s["family_id"] in lecture_seg_families
    ]
    sample_db_overlaps = [
        s["index"] for s in samples if db_family_counts.get(s["family_id"], 0) > 0
    ]
    duplicate_db_statements = sum(max(0, cnt - 1) for cnt in db_norm_counts.values())
    duplicate_sample_statements = sum(max(0, cnt - 1) for cnt in sample_norms.values())

    used_materials = [
        {
            "component": "lecture_module",
            "ref": f"backend/app/lectures.py ({topic_id}, {lecture_segments_count} сегм.)",
            "rights_note": "Права на исходные тексты лекций проверяются отдельно от лицензии TTS.",
        },
        {
            "component": "generator_primary",
            "ref": f"{rel_file}:{fn.__name__ if fn else 'missing'}",
            "rights_note": "Требуется фиксация правового основания (self_created / employee_work / commissioned_work и т.д.).",
        },
        {
            "component": "generator_subfamilies",
            "ref": f"{len(sub_entries)} доп. функций в backend/app/generators_subfamilies.py" if sub_entries else "не используются",
            "rights_note": "Должны входить в декларацию / договор того же семейства.",
        },
        {
            "component": "python_stdlib",
            "ref": "random, math, fractions (Python 3.12 PSF License)",
            "rights_note": "Стандартная библиотека, сторонние банки задач не импортируются.",
        },
    ]

    stats = _summarize_topic_tasks(db, topic_id)
    plot_variants = _extract_plot_variants("\n".join(combined_sources), samples)
    change_history = _git_change_history(rel_file)

    return {
        "topic_id": topic.id,
        "title": topic.title,
        "subject": topic.subject,
        "exam_type": topic.exam_type,
        "kim_number": topic.kim_number,
        "generator_file": rel_file,
        "generator_function": fn.__name__ if fn else None,
        "subfamily_functions": sub_entries,
        "source_template": primary_source,
        "plot_variants": plot_variants,
        "sample_generations": samples,
        "used_materials": used_materials,
        "change_history": change_history,
        "potential_overlaps": {
            "duplicate_db_statements": duplicate_db_statements,
            "duplicate_sample_statements": duplicate_sample_statements,
            "unique_db_families": len(db_family_counts),
            "sample_indices_sharing_lecture_family": sample_lecture_overlaps,
            "sample_indices_sharing_db_family": sample_db_overlaps,
        },
        "valid_legal_bases": sorted(VALID_LEGAL_BASES),
        "approval_checklist_required": APPROVAL_CHECKLIST_ITEMS,
        "subfamilies_in_db": build_subfamilies_breakdown(db, topic_id),
        **stats,
    }
