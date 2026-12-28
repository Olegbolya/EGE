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


def _norm_key(text: str) -> str:
    s = str(text or "")
    s = re.sub(r"```(?:python)?\s*", " ", s, flags=re.IGNORECASE)
    s = s.replace("```", " ").replace("`", "").replace("**", "")
    return re.sub(r"\s+", " ", s).strip()


def _seeded_bank_norm_keys(topic_id: str) -> set[str]:
    """Return normalized statement keys of ALL seeded bank tasks for topic_id (L03 zero-collision)."""
    from app.generators import generate_batch_for_topic
    from app.topic_seeds import TOPIC_SEED_PREFIXES

    prefixes: list[int] = []
    if topic_id in TOPIC_SEED_PREFIXES:
        prefixes.append(TOPIC_SEED_PREFIXES[topic_id])
    # Historical early prefixes observed for inf-1 / inf-2
    if topic_id == "inf-1":
        prefixes.append(103)
    elif topic_id == "inf-2":
        prefixes.append(104)

    keys: set[str] = set()
    for p in prefixes:
        try:
            for item in generate_batch_for_topic(topic_id, counts={1: 5, 2: 4, 3: 3}, seed_prefix=p):
                nk = _norm_key(item.get("statement_md", ""))
                if nk:
                    keys.add(nk)
        except Exception:
            pass
    return keys


def _pilot_override_segment(topic_id: str, k: int, total_k: int, tier: str) -> dict[str, Any] | None:
    """Curated Section 8 editorial pilot drafts (bezshpor-plan-27)."""
    if topic_id == "math-5" and k == 2:
        return {
            "id": "math-5-ex2",
            "title": f"Разбор задачи 2 из {total_k} (Средний уровень): Независимые события (пилот)",
            "segment_role": "worked_example",
            "editorial_pilot": True,
            "example_num": 2,
            "example_total": total_k,
            "complexity_tier": tier,
            "difficulty_label": "Средний уровень",
            "problem_statement": (
                "В музыкальном приложении при каждом запуске отдельно выбираются заставка и звук. "
                "Любая из пяти заставок и любой из четырёх звуков равновероятны, выборы независимы. "
                "Две заставки тёмные. Один звук короткий. Какова вероятность одновременно получить тёмную заставку и короткий звук? "
                "Запишите десятичную дробь."
            ),
            "speech": (
                "Задача 2 из 3, средний уровень, пилот редакции. "
                "Условие: в музыкальном приложении при каждом запуске отдельно выбираются заставка и звук. "
                "Любая из пяти заставок и любой из четырёх звуков равновероятны, выборы независимы. "
                "Две заставки тёмные. Один звук короткий. Какова вероятность одновременно получить тёмную заставку и короткий звук? "
                "Представь таблицу из пяти строк и четырёх столбцов. В каждой клетке — один запуск. "
                "Подходит одна из двух тёмных строк и единственный короткий столбец. Таких клеток две из двадцати. "
                "Получаем две двадцатых, то есть ноль целых одна десятая. Именно поэтому здесь можно умножить две пятых на одну четвёртую. "
                "Если хочется сложить вероятности — остановись! При сложении ты учитываешь и тёмную заставку с длинным звуком."
            ),
            "formula_or_code": (
                "Таблица исходов: 5 строк × 4 столбца = 20 клеток\n"
                "Тёмные заставки: 2 строки\n"
                "Короткий звук: 1 столбец\n"
                "Подходит: 2 × 1 = 2 клетки из 20\n"
                "P = 2/20 = 2/5 · 1/4 = 0,1"
            ),
            "kind": "math",
            "widget": {"type": "worked_example", "params": {"kim": "OUT_OF_KIM"}},
            "alt_simpler": "Обведи 2 подходящие строки из 5, затем оставь в каждой только 1 нужный столбец из 4.",
            "alt_example": "P(тёмная И короткий) = 2/20 = 0,1. Если получил 0,65 — ты сложил вероятности вместо умножения.",
            "faq": [{"q": "Почему нельзя сложить 2/5 и 1/4?", "a": "При сложении попадает и тёмная заставка с длинным звуком — а нужны ОБА условия сразу."}],
            "check": {
                "q": "В музыкальном приложении независимо выбирают одну из 5 заставок (2 тёмные) и один из 4 звуков (1 короткий). Какова вероятность одновременно получить тёмную заставку и короткий звук? Запишите десятичную дробь.",
                "answer": "0.1",
                "answer_type": "decimal",
                "step_hint": "Представь таблицу 5 × 4 и отметь клетки, где одновременно тёмная строка и короткий столбец.",
                "mistake_reason": "Частая ошибка — сложить вероятности `2/5 + 1/4 = 0,65` вместо умножения (тогда попадают лишние пары с длинным звуком или светлой заставкой).",
                "mistake_guide": "Если получилось 0,65 — ты сложил вероятности вместо умножения. Если 0,5 — ты посчитал только долю тёмных заставок без условия про короткий звук.",
                "wrong_answer_feedback": {
                    "0.65": "Ты сложил вероятности `2/5 + 1/4 = 0,65`! При сложении учитываются и лишние пары. Для одновременного события «И» умножаем: `2/5 · 1/4 = 0,1`.",
                    "0.5": "Число `0,5` — это только доля тёмных заставок (или `2/4`), без учёта обоих независимых выборов в таблице `5 × 4 = 20`.",
                    "0.4": "Это вероятность одной лишь тёмной заставки (`2/5 = 0,4`), но нужен ещё и короткий звук (`1/4`).",
                },
                "hint": "Раздели число подходящих клеток на общее число клеток таблицы 5 × 4 = 20.",
                "explanation": "Всего равновероятных пар `5 × 4 = 20`. Подходят `2 × 1 = 2` пары (2 тёмные заставки × 1 короткий звук). Вероятность: `2/20 = 0,1`.",
                "transfer": {
                    "q": "В том же приложении какова вероятность получить тёмную заставку с любым из трёх остальных (не коротких) звуков? Запишите десятичную дробь.",
                    "answer": "0.3",
                    "answer_type": "decimal",
                    "step_hint": "В таблице `5 × 4` возьми 2 тёмные строки и 3 столбца с длинными звуками.",
                    "explanation": "Подходят `2 × 3 = 6` клеток из `20`. Вероятность: `6/20 = 0,3`.",
                },
            },
        }
    if topic_id == "oge-inf-1" and k == 1:
        return {
            "id": "oge-inf-1-ex1",
            "title": f"Разбор задачи 1 из {total_k} (Базовый уровень): Единицы и пробелы (пилот)",
            "segment_role": "worked_example",
            "editorial_pilot": True,
            "example_num": 1,
            "example_total": total_k,
            "complexity_tier": tier,
            "difficulty_label": "Базовый уровень",
            "problem_statement": (
                "На табло хранится строка «ЛЁД И СНЕГ». Кавычки не входят в строку. "
                "Каждый символ, в том числе пробел, занимает ровно 16 бит. Служебных данных нет. "
                "Сколько байтов занимает строка?"
            ),
            "speech": (
                "Задача 1 из 2, базовый уровень, пилот редакции. "
                "Условие: на табло хранится строка ЛЁД И СНЕГ. Кавычки не входят в строку. "
                "Каждый символ, в том числе пробел, занимает ровно шестнадцать бит. Служебных данных нет. "
                "Сколько байтов занимает строка? "
                "Первое слово лёд. Затем пробел. Дальше союз и. Ещё один пробел. Последнее слово снег. В словах три плюс один плюс четыре — восемь букв. Между словами два пробела. "
                "Получилось десять клеток. На каждую приходится шестнадцать бит, то есть два байта. "
                "Всего десять умножить на два — двадцать байт. "
                "Ошибка шестнадцать означает, что потеряны два пробела. Ошибка сто шестьдесят — ты посчитал биты вместо байтов!"
            ),
            "formula_or_code": (
                "«Л·Ё·Д·␣·И·␣·С·Н·Е·Г»\n"
                "# Букв: 3 + 1 + 4 = 8\n"
                "# Пробелов: 2  => всего 10 символов\n"
                "# 16 бит = 16 / 8 = 2 байта\n"
                "# Ответ: 10 × 2 = 20"
            ),
            "kind": "inf",
            "widget": {"type": "python_sandbox", "params": {"kim": "OUT_OF_KIM"}},
            "alt_simpler": "Вставь точку вместо каждого пробела и посчитай все клетки, затем умножь на 2 байта.",
            "alt_example": "Убрать оба пробела: останется 8 символов × 2 байта = 16 байт (уменьшение на 4 байта).",
            "faq": [{"q": "Почему ответ не 16 и не 160?", "a": "16 — забыли 2 пробела; 160 — это биты, а в вопросе просят байты (делим на 8)."}],
            "check": {
                "q": "На табло хранится строка «ЛЁД И СНЕГ» (без кавычек). Каждый символ, включая пробелы, занимает 16 бит. Сколько байтов занимает вся строка?",
                "answer": "20",
                "answer_type": "integer",
                "step_hint": "Поставь точку вместо каждого пробела, сосчитай ВСЕ символы в строке и переведи 16 бит в байты.",
                "mistake_reason": "Две главные ошибки: потерять два пробела (получится 16 байт) либо забыть перевести биты в байты делением на 8 (получится 160 бит).",
                "mistake_guide": "Если получилось 16 — потеряны 2 пробела. Если 160 — ты нашёл биты, а в вопросе просят байты (делим на 8).",
                "wrong_answer_feedback": {
                    "16": "Ты посчитал только буквы (`3 + 1 + 4 = 8` × 2 байта = `16`), но забыл **два пробела**! Всего `10` символов × `2` байта = `20` байт.",
                    "160": "Число `160` — это объём в **битах** (`10 × 16`), а в вопросе просят **байты**. Раздели на `8`: `160 / 8 = 20` байт.",
                    "10": "Число `10` — это количество символов (8 букв + 2 пробела), но каждый символ весит `16 бит = 2 байта`. Умножь на `2`.",
                },
                "hint": "1 символ = 16 бит = 2 байта. Всего 8 букв и 2 пробела = 10 символов.",
                "explanation": "Букв: `3 (ЛЁД) + 1 (И) + 4 (СНЕГ) = 8`. Пробелов: `2`. Всего `10` символов. Каждый занимает `16 / 8 = 2` байта. Объём: `10 × 2 = 20` байт.",
                "transfer": {
                    "q": "Если убрать оба пробела из строки «ЛЁД И СНЕГ» (оставив только буквы, по 16 бит на символ), на сколько байтов уменьшится объём строки?",
                    "answer": "4",
                    "answer_type": "integer",
                    "step_hint": "Посчитай, сколько символов исчезло при удалении двух пробелов.",
                    "explanation": "Каждый пробел занимает `16 бит = 2 байта`. Два пробела занимают `2 × 2 = 4` байта.",
                },
            },
        }
    return None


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
    # L01: NEVER truncate the condition or final question sentence!
    stmt_text = _clean_spoken_literals(_strip_md_inline(task.get("statement_md", "")))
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
    if hint_1 and len(hint_1) <= 180:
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
    for attempt in range(80):
        t = generate_task(topic_id, diff, seed=seed_base + attempt * 19)
        key = _norm_key(t.get("statement_md") or "")
        if key and key not in used_statements:
            used_statements.add(key)
            return t
    return generate_task(topic_id, diff, seed=seed_base + 9999)


def _make_worked_segment(
    topic_id: str,
    topic_idx: int,
    k: int,
    total_k: int,
    tier: str,
    diff: int,
    used_statements: set[str],
) -> dict[str, Any]:
    pilot = _pilot_override_segment(topic_id, k, total_k, tier)
    if pilot is not None:
        ps_k = _norm_key(pilot.get("problem_statement", ""))
        cq_k = _norm_key((pilot.get("check") or {}).get("q", ""))
        if ps_k:
            used_statements.add(ps_k)
        if cq_k:
            used_statements.add(cq_k)
        return pilot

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
            "answer_type": twin.get("answer_type"),
            "step_hint": _strip_md_inline(twin_hints[0]) if twin_hints else "Начни с первого шага, как в примере выше.",
            "mistake_guide": _strip_md_inline(twin_hints[1] if len(twin_hints) > 1 else (twin_hints[0] if twin_hints else "Проверь промежуточные вычисления.")),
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

        # L03: Pre-populate used keys with ALL seeded bank tasks for this topic (incl. historical prefixes)
        used_stmts: set[str] = _seeded_bank_norm_keys(topic_id)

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
                    used_stmts.add(_norm_key(s.get("problem_statement", "")))
                if len(easy_hard) < target_k:
                    for k in range(len(easy_hard) + 1, target_k + 1):
                        segs.append(_make_worked_segment(topic_id, topic_idx, k, target_k, tier, 3, used_stmts))
                continue

        # All other lectures: append K distinct generated worked-task walkthroughs + twin checks
        diffs = _DIFF_PLAN[target_k]
        for k, diff in enumerate(diffs, start=1):
            segs.append(_make_worked_segment(topic_id, topic_idx, k, target_k, tier, diff, used_stmts))
