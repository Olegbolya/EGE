from __future__ import annotations

import re
from typing import Any

from app.generators import generate_task

# Complexity-scaled worked example counts at the end of every lecture:
# - basic (2 tasks): foundational / 1-step exam topics
# - medium (3 tasks): multi-step standard topics (including inf-1)
# - high (4 tasks): Part-2 / high-weight / hardest topics
HIGH_COMPLEXITY_TOPICS: frozenset[str] = frozenset({
    "math-12", "math-13", "math-14",
    "inf-7", "inf-14",
    "oge-inf-12",
})

BASIC_COMPLEXITY_TOPICS: frozenset[str] = frozenset({
    "oge-math-1", "oge-math-2", "oge-math-3", "oge-math-4", "oge-math-5",
    "oge-math-6", "oge-math-7", "oge-math-8", "oge-math-9", "oge-math-10",
    "oge-inf-1", "oge-inf-2", "oge-inf-4", "oge-inf-5", "oge-inf-6",
    "oge-inf-7", "oge-inf-8", "oge-inf-9", "oge-inf-10",
    "math-4", "math-8", "math-10",
    "inf-3", "inf-10",
})

_DIFF_PLAN: dict[int, list[int]] = {
    2: [1, 3],
    3: [1, 2, 3],
    4: [1, 2, 3, 3],
}

_DIFF_LABEL: dict[int, str] = {
    1: "Базовый уровень",
    2: "Средний уровень",
    3: "Повышенный уровень",
}

_TIER_RU: dict[str, str] = {
    "basic": "базовому",
    "medium": "среднему",
    "high": "повышенному",
}

_CODE_BLOCK_RE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def topic_complexity_info(topic_id: str) -> tuple[str, int]:
    if topic_id in HIGH_COMPLEXITY_TOPICS:
        return ("high", 4)
    if topic_id in BASIC_COMPLEXITY_TOPICS:
        return ("basic", 2)
    return ("medium", 3)


def _strip_md_inline(text: str) -> str:
    s = re.sub(r"```(?:python)?\s*\n(.*?)```", " ", str(text or ""), flags=re.DOTALL | re.IGNORECASE)
    s = s.replace("**", "").replace("`", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _clean_board_text(text: str) -> str:
    s = str(text or "").replace("**", "").replace("`", "")
    return s.strip()


def _ru_task_word(n: int) -> str:
    if n == 1:
        return "задачу"
    if 2 <= n <= 4:
        return "задачи"
    return "задач"


def _build_worked_board(task: dict[str, Any], is_inf_topic: bool) -> str:
    stmt = str(task.get("statement_md") or "")
    sol = str(task.get("solution_md") or "")
    ans = str(task.get("answer") or "")
    lines: list[str] = []

    code_match = _CODE_BLOCK_RE.search(stmt)
    if code_match:
        code_lines = [ln.rstrip() for ln in code_match.group(1).splitlines() if ln.strip()]
        lines.extend(code_lines[:5])
        lines.append("# --- Решение по шагам ---")

    raw_sol_lines = [_clean_board_text(ln) for ln in sol.splitlines() if ln.strip()]
    # Keep concise step lines without duplicating an identical final answer line
    for ln in raw_sol_lines:
        if ln.lower().startswith("ответ:"):
            continue
        if len(ln) > 120:
            parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", ln) if p.strip()]
            lines.extend(parts[:2])
        else:
            lines.append(ln)
        if len(lines) >= 8:
            break

    if not lines:
        hints = task.get("hints") or []
        if hints:
            lines.append(_clean_board_text(hints[0]))

    ans_line = f"# Ответ: {ans}" if is_inf_topic else f"Ответ: {ans}"
    if ans and len(lines) < 9:
        lines.append(ans_line)
    elif ans and lines:
        lines[-1] = ans_line

    return "\n".join(lines[:9])


def _clean_spoken_literals(text: str) -> str:
    s = str(text or "")
    # Replace long cipher/uppercase/binary strings with natural spoken phrase
    s = re.sub(r"\b[01]{6,}\b", "двоичной цепочки из условия", s)
    s = re.sub(r"\b[A-ZА-ЯЁ]{6,}\b", lambda m: m.group(0) if re.fullmatch(r"[А-ЯЁ]+", m.group(0)) else "заданной строки из условия", s)
    # Replace comma-separated glob/file-name lists like x9y.dat, c2d.dat, c3de.dat
    s = re.sub(r"(?:\b[\w*?.]+\.(?:txt|dat|pdf|docx|rtf|bak|txtx|csv|jpg|png)\b[\s,;]*){2,}", "списка файлов с экрана ", s, flags=re.IGNORECASE)
    s = re.sub(r"\b[\w*?.]+\.(txt|dat|pdf|docx|rtf|bak|txtx|csv|jpg|png)\b", lambda m: f"файл с расширением {m.group(1)}", s, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s).strip()


def _build_worked_speech(
    task: dict[str, Any],
    k: int,
    total_k: int,
    tier: str,
    diff: int,
    exam_type: str,
    is_inf_topic: bool,
) -> str:
    exam_lbl = "ОГЭ" if exam_type == "oge" else "ЕГЭ"
    kim = str(task.get("kim_number") or "").strip()
    kim_phrase = f"номер {kim}" if kim else "по текущей теме"
    diff_lbl = _DIFF_LABEL[diff].lower()
    ans = _clean_spoken_literals(_strip_md_inline(task.get("answer", "")))
    hints = task.get("hints") or []
    hint_1 = _clean_spoken_literals(_strip_md_inline(hints[0])) if hints else ""
    sol_text = _clean_spoken_literals(_strip_md_inline(task.get("solution_md", "")))
    stmt_text = _clean_spoken_literals(_strip_md_inline(task.get("statement_md", "")))
    if len(stmt_text) > 180:
        stmt_text = stmt_text[:177].rsplit(" ", 1)[0] + "…"
    # Remove duplicate "Ответ: ..." tail from spoken solution text
    sol_spoken = re.sub(r"\s*Ответ:.*$", "", sol_text, flags=re.IGNORECASE).strip()

    parts: list[str] = []
    if k == 1:
        parts.append(
            f"Переходим к разбору задач! Эта тема относится к {_TIER_RU[tier]} уровню сложности, "
            f"поэтому разберём {total_k} {_ru_task_word(total_k)} подряд — от базовой к более сложной."
        )
    parts.append(f"Задача {k} из {total_k}, {diff_lbl}, формат {exam_lbl} {kim_phrase}.")
    if stmt_text:
        parts.append(f"Условие: {stmt_text}")
    if hint_1 and len(hint_1) <= 130:
        parts.append(f"Идея решения: {hint_1}")
    if sol_spoken:
        parts.append(f"Выполняем по шагам: {sol_spoken}")
    if ans:
        parts.append(f"Итоговый ответ: {ans}. Проверь, что все знаки и единицы измерения сходятся!")
    if k == total_k:
        parts.append(
            "Отлично! Теперь попробуй мини-проверку ниже и переходи к песочнице и контрольной."
            if is_inf_topic
            else "Отлично! Закрепи приём на мини-проверке ниже и переходи к практике и контрольной."
        )
    return " ".join(parts)


def _generate_distinct_task(
    topic_id: str,
    diff: int,
    seed_base: int,
    used_statements: set[str],
) -> dict[str, Any]:
    for attempt in range(25):
        t = generate_task(topic_id, diff, seed=seed_base + attempt * 7)
        key = str(t.get("statement_md") or "").strip()
        if key and key not in used_statements:
            used_statements.add(key)
            return t
    return generate_task(topic_id, diff, seed=seed_base + 999)


def _make_worked_segment(
    topic_id: str,
    topic_idx: int,
    k: int,
    total_k: int,
    tier: str,
    diff: int,
    used_statements: set[str],
) -> dict[str, Any]:
    task = _generate_distinct_task(topic_id, diff, 91_000 + topic_idx * 100 + k * 13, used_statements)
    twin = _generate_distinct_task(topic_id, diff, 96_000 + topic_idx * 100 + k * 17, used_statements)
    is_inf_topic = "inf" in topic_id
    exam_type = str(task.get("exam_type") or ("oge" if topic_id.startswith("oge-") else "ege"))
    kim = str(task.get("kim_number") or "")
    kim_title = f"КИМ №{kim}" if kim else "экзаменационный пример"
    diff_lbl = _DIFF_LABEL[diff]
    hints = list(task.get("hints") or [])
    twin_hints = list(twin.get("hints") or [])
    board_code = _build_worked_board(task, is_inf_topic)

    return {
        "id": f"{topic_id}-ex{k}",
        "title": f"Разбор задачи {k} из {total_k} ({diff_lbl}): {kim_title}",
        "segment_role": "worked_example",
        "example_num": k,
        "example_total": total_k,
        "complexity_tier": tier,
        "difficulty_label": diff_lbl,
        "problem_statement": str(task.get("statement_md") or "").strip(),
        "speech": _build_worked_speech(task, k, total_k, tier, diff, exam_type, is_inf_topic),
        "formula_or_code": board_code,
        "kind": "inf" if is_inf_topic else "math",
        "widget": {"type": "python_sandbox" if is_inf_topic else "worked_example", "params": {"kim": kim}},
        "alt_simpler": _strip_md_inline(hints[0]) if hints else "Выпиши данные и выполняй вычисления по одному действию.",
        "alt_example": _strip_md_inline(task.get("solution_md") or ""),
        "faq": [
            {
                "q": "Где здесь чаще всего ошибаются на экзамене?",
                "a": _strip_md_inline(hints[1] if len(hints) > 1 else (hints[0] if hints else "В знаках, границах и формате ответа.")),
            }
        ],
        "check": {
            "q": str(twin.get("statement_md") or "").strip(),
            "answer": str(twin.get("answer") or "").strip(),
            "step_hint": _strip_md_inline(twin_hints[0]) if twin_hints else "Начни с первого шага, как в примере выше.",
            "hint": _strip_md_inline(twin_hints[1] if len(twin_hints) > 1 else (twin_hints[0] if twin_hints else "Проверь промежуточные вычисления.")),
            "explanation": _strip_md_inline(twin.get("solution_md") or ""),
        },
    }


def attach_worked_examples(lectures: dict[str, dict[str, Any]]) -> None:
    """Attach complexity-scaled worked task walkthroughs to the end of all 52 lectures (idempotent)."""
    for topic_idx, (topic_id, lec) in enumerate(sorted(lectures.items()), start=1):
        segs = lec.get("segments")
        if not isinstance(segs, list) or not segs:
            continue

        tier, target_k = topic_complexity_info(topic_id)
        lec["complexity_tier"] = tier
        lec["worked_examples_count"] = target_k

        # Idempotent guard: already populated with exact count
        existing_ex = [s for s in segs if s.get("segment_role") == "worked_example"]
        if len(existing_ex) >= target_k:
            continue

        # Hand-crafted worked examples already inside inf-1 (3 tasks)
        if topic_id == "inf-1":
            continue

        # oge-math-1..12 already have hand-crafted easy & hard OGE examples at the tail
        if topic_id.startswith("oge-math-"):
            easy_hard = [
                s for s in segs
                if "пример огэ" in str(s.get("title") or "").lower()
            ]
            if len(easy_hard) >= 2:
                for ex_i, s in enumerate(easy_hard[:2], start=1):
                    s["segment_role"] = "worked_example"
                    s["example_num"] = ex_i
                    s["example_total"] = target_k
                    s["complexity_tier"] = tier
                    s["difficulty_label"] = "Базовый уровень" if ex_i == 1 else "Повышенный уровень"
                    if not s.get("problem_statement"):
                        first_sent = re.split(r"(?<=[.!?])\s+", str(s.get("speech") or "").strip())[0]
                        s["problem_statement"] = f"**{s['title']}.** {first_sent}"
                if len(easy_hard) < target_k:
                    used: set[str] = set()
                    for k in range(len(easy_hard) + 1, target_k + 1):
                        segs.append(_make_worked_segment(topic_id, topic_idx, k, target_k, tier, 3, used))
                continue

        # All other lectures: append K distinct generated worked-task walkthroughs + twin checks
        used_stmts: set[str] = set()
        diffs = _DIFF_PLAN[target_k]
        for k, diff in enumerate(diffs, start=1):
            segs.append(_make_worked_segment(topic_id, topic_idx, k, target_k, tier, diff, used_stmts))
