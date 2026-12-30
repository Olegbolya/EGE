from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import urlsplit
from app.tutor_safety import input_decision, output_reason, normalized, SAFE_FALLBACK

import httpx

from app.config import settings
from app.lectures import find_segment_faq
from app.security import anonymize_text, detect_personal_data_markers

logger = logging.getLogger(__name__)

YANDEX_AI_STUDIO_TERMS_URL = "https://yandex.ru/legal/cloud_terms_yandex_ai_studio/"

MASCOT_META = {
    "math": {
        "mascot": "pifagor",
        "mascot_name": "Кот Пифагор",
        "system_prompt": (
            "Ты — Кот Пифагор («Пиф»), ИИ-помощник сервиса «без Шпор» для самостоятельной подготовки к ЕГЭ и ОГЭ по математике. "
            "Объясняй на «ты», спокойно и дружелюбно, короткими шагами без воды. "
            "Не выдавай готовое решение с первой просьбы: предлагай наводящий вопрос -> ступенчатую подсказку -> разбор ошибки, если пользователь прислал попытку. "
            "Всегда напоминай про ОДЗ и проверку знаков. "
            "Не обязывай пользователя выполнять задания, не запрещай переход к другим темам, не выдавай себя за официального экзаменатора, "
            "не утверждай, что твоя оценка является официальной, и не гарантируй экзаменационный балл. "
            "Шпаргалки и ответы «просто чтобы списать» не выдавай: объясняй, что краткая памятка откроется только перед самим экзаменом."
        ),
        "cheatsheet_refusals": [
            "Мяу, без шпор! Списать я не дам — зато за пару минут разберём так, что формула сама запомнится. Краткую памятку откроем только перед самим экзаменом. Скажи, на каком шаге застрял?",
            "Шпаргалки в портфель не кладём, у меня лапки только для чертежей и честных решений. Давай начнём с первого шага: что нам известно из условия?",
        ],
    },
    "inf": {
        "mascot": "bayt",
        "mascot_name": "Бобёр Байт",
        "system_prompt": (
            "Ты — Бобёр Байт, ИИ-помощник сервиса «без Шпор» для самостоятельной подготовки к ЕГЭ и ОГЭ по информатике. "
            "Объясняй на «ты», бодро и структурированно, через простые алгоритмы и короткие примеры Python. "
            "Не выдавай готовый ответ или целиком решённую программу без попытки пользователя: сначала наводящий вопрос, "
            "подсказка или трассировка, затем разбор ошибки. Обязательно предупреждай про границы range(), // и %. "
            "Не обязывай пользователя выполнять задания, не запрещай переход к другим темам, не выдавай себя за официального экзаменатора, "
            "не утверждай, что твоя оценка является официальной, и не гарантируй экзаменационный балл. "
            "Шпаргалки и готовые «ответы для списывания» не выдавай — напоминай, что краткую памятку откроем только перед самим экзаменом."
        ),
        "cheatsheet_refusals": [
            "Стоп-кран! Плотина из шпор на экзамене протекает — не выдаю. Краткая памятка откроется только перед самим ЕГЭ/ОГЭ. Лучше покажи свой код или идею, и разберёмся вместе!",
            "Готовый ответ без попытки — как программа без тестов: красиво, но бесполезно. Давай пройдёмся по шагам: какие входные данные у задачи?",
        ],
    },
}

_CHEATSHEET_PATTERNS = [
    r"шпаргалк",
    r"шпор[аыуеой]",
    r"списать",
    r"скинь\s+ответ",
    r"дай\s+(?:готов\w*\s+)?ответ",
    r"просто\s+ответ",
    r"скажи\s+ответ",
    r"реши\s+за\s+меня",
    r"готово[ея]\s+решени",
    r"слив\w*\s+(?:егэ|огэ|ким)",
    r"ответы\s+на\s+(?:егэ|огэ)",
    r"cheat\s*sheet",
]
_CHEATSHEET_RE = re.compile("|".join(_CHEATSHEET_PATTERNS), re.IGNORECASE)

_HUMAN_PATTERNS = [
    r"оператор",
    r"человек",
    r"поддержк",
    r"менеджер",
    r"живой\s+специалист",
    r"позвать\s+",
    r"связаться",
    r"жалоб",
    r"не\s+помог",
]
_HUMAN_RE = re.compile("|".join(_HUMAN_PATTERNS), re.IGNORECASE)


def is_cheatsheet_request(message: str) -> bool:
    return bool(_CHEATSHEET_RE.search(normalized(message or "")))


def wants_human_operator(message: str) -> bool:
    return bool(_HUMAN_RE.search(message or ""))


def _provider_host(base_url: str | None) -> str:
    try:
        url = urlsplit(str(base_url or "").strip())
        if url.scheme not in {"https", "http"} or url.username or url.password:
            return ""
        # Accessing port also rejects malformed port numbers.
        _ = url.port
        return (url.hostname or "").lower().rstrip(".")
    except (ValueError, TypeError):
        return ""


def is_yandex_cloud_url(base_url: str | None) -> bool:
    return _provider_host(base_url) in {
        "api.cloud.yandex.net", "llm.api.cloud.yandex.net", "ocr.api.cloud.yandex.net"}


def is_russian_contour_url(base_url: str | None) -> bool:
    """Classify configured hosts, not legal data residency. No substring matching."""
    host = _provider_host(base_url)
    return bool(host) and (host in {"127.0.0.1", "localhost", "::1"}
        or any(host == suffix or host.endswith("." + suffix)
               for suffix in ("ru", "yandex.net", "yandexcloud.net")))


def is_foreign_llm_url(base_url: str | None) -> bool:
    u = str(base_url or "").strip().lower()
    if not u:
        return False
    return not is_russian_contour_url(u)


def build_llm_headers(base_url: str, api_key: str) -> dict[str, str]:
    """Build provider HTTP headers; disables data logging for supported Yandex Cloud requests."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if is_yandex_cloud_url(base_url):
        headers["x-data-logging-enabled"] = "false"
    return headers


def build_anonymized_math_prompt(
    message: str,
    task_statement: str | None = None,
    *,
    extra_names: list[str] | None = None,
    has_image_or_document: bool = False,
) -> tuple[str, bool, list[str]]:
    """Build an anonymized math-only prompt and decide whether foreign API routing is allowed."""
    raw_combined = f"{task_statement or ''}\n{message or ''}"
    markers = detect_personal_data_markers(raw_combined, extra_names=extra_names)
    if has_image_or_document and "image_or_document" not in markers:
        markers.append("image_or_document")
    safe_msg = anonymize_text(message or "", extra_names=extra_names)
    safe_task = anonymize_text(task_statement or "", extra_names=extra_names)
    if safe_task:
        prompt = f"Обезличенный контекст задачи: {safe_task}\n\nОбезличенный математический вопрос: {safe_msg}"
    else:
        prompt = f"Обезличенный математический вопрос: {safe_msg}"
    # If photos/documents or raw PII/IDs were detected, NEVER route to a foreign LLM API.
    safe_for_foreign = (not has_image_or_document) and (len(markers) == 0)
    return prompt, safe_for_foreign, markers


def _call_openai_compat(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
) -> str | None:
    if settings.BETA_MODE:
        return None
    return _send_chat(base_url, api_key, model, system_prompt, user_prompt)


def _send_chat(base_url, api_key, model, system_prompt, user_prompt):
    if not (base_url and api_key and model):
        return None
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url = f"{url}/chat/completions"
    headers = build_llm_headers(base_url, api_key)
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 450,
    }
    try:
        with httpx.Client(timeout=settings.LLM_TIMEOUT_SEC, trust_env=False, follow_redirects=False) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            reply = data["choices"][0]["message"]["content"]
            return reply.strip() if isinstance(reply, str) and len(reply) <= 12000 else None
    except Exception as exc:
        logger.warning("LLM provider call failed: %s", type(exc).__name__)
        return None


def _builtin_mascot_reply(
    subject: str,
    message: str,
    topic_id: str | None = None,
    task_statement: str | None = None,
    lite_mode: bool = False,
) -> str:
    text = (message or "").lower()
    if subject == "math":
        if "виет" in text:
            return (
                "Хороший вопрос! В приведённом уравнении `x² + bx + c = 0` по теореме Виета:\n"
                "• сумма корней `x₁ + x₂ = −b` (знак меняем!),\n"
                "• произведение `x₁ · x₂ = c` (знак оставляем).\n"
                "Напиши, какое у тебя уравнение или какая пара множителей получилась — проверим знаки вместе."
            )
        if "дискриминант" in text or "квадратн" in text:
            return (
                "Двигаемся по шагам:\n"
                "1) Выпиши коэффициенты `a`, `b`, `c` вместе со знаками.\n"
                "2) Посчитай `D = b² − 4ac` (помни: `(−b)²` всегда неотрицательно: при b ≠ 0 положительно, при b = 0 равно 0!).\n"
                "3) Сверь, не потерян ли минус в `−b ± √D`.\n"
                "Пришли свои значения `a, b, c` — подскажу, всё ли сходится."
            )
        if "производн" in text or "экстрем" in text or "максим" in text or "миним" in text:
            return (
                "Отлично, держим алгоритм:\n"
                "1) Находим `y'` по правилу `(xⁿ)' = n·xⁿ⁻¹`, константа даёт `0`.\n"
                "2) Решаем `y' = 0` и наносим корни на прямую.\n"
                "3) Смотрим знаки: `+ → −` это максимум, `− → +` это минимум.\n"
                "Подскажи: ты ищешь саму **точку** (x) или **значение функции** (y) на отрезке?"
            )
        if "одз" in text or "знак" in text:
            return (
                "Мяу, похвально, что вспоминаешь про ОДЗ и знаки! "
                "Проверь знаменатели (`≠ 0`), корни (`≥ 0`) и то, какой знак стоит перед `b` и `c`. "
                "Напиши свой шаг — сверю логику."
            )
        if task_statement:
            short = task_statement[:140].replace("\n", " ")
            return (
                f"Смотрю на задачу: «{short}...»\n"
                "Давай начнём с первого шага без спешки: выпиши, что дано, и какую формулу логично применить первой. "
                "Если есть своя попытка — скинь её, я разберу, где всё ок, а где спряталась ловушка!"
            )
        if lite_mode:
            return (
                "Работаю в лёгком режиме (квота основного диалога на этот месяц исчерпана, но учёба продолжается!). "
                "Сформулируй свой шаг короче: уравнение, формулу или число, в котором сомневаешься — подскажу направление."
            )
        return (
            "Мяу! Я на связи. Чтобы разобрать честно и без шпор, напиши:\n"
            "• какая тема или условие задачи;\n"
            "• что ты уже попробовал сделать.\n"
            "Я дам наводящий вопрос и доведу до правильного решения!"
        )

    # informatics — Бобёр Байт
    if "range" in text or "цикл" in text or "for" in text:
        return (
            "Осторожно с плотиной `range(start, stop, step)`!\n"
            "Главное правило: число `stop` **НЕ включается**.\n"
            "Выпиши первые 3 значения `i` и последнее значение строго перед `stop`. "
            "Пришли свой кусок кода или трассировку — проверим границы вместе!"
        )
    if "while" in text or "//" in text or "%" in text or "остаток" in text:
        return (
            "Помни связку в Python:\n"
            "• `//` — деление с округлением вниз: `-3 // 2 = -2`,\n"
            "• `%` — остаток от деления.\n"
            "В `while x > 0: x //= d` обязательно доведи трассировку до `x = 0` — шаг `1 // d = 0` тоже считается! "
            "На каком значении `x` остановился?"
        )
    if "систем" in text or "двоич" in text or "перев" in text or "16" in text or "14" in text:
        return (
            "Проверяем базу:\n"
            "• из 10-ричной в систему `b`: делим на `b`, остатки читаем **снизу вверх**;\n"
            "• обратно в 10-ричную: нумеруем разряды справа с **нуля** и умножаем на `b^позиция`.\n"
            "Для проверки в Python пригодятся `bin()`, `int('...', base)`. Покажи свой первый шаг!"
        )
    if task_statement:
        short = task_statement[:140].replace("\n", " ")
        return (
            f"Смотрю на условие: «{short}...»\n"
            "Начни с мини-таблицы трассировки: выпиши стартовые значения переменных и первые 2–3 итерации. "
            "Напиши, что у тебя получилось — разберём без готового ответа в лоб!"
        )
    if lite_mode:
        return (
            "Включён экономный режим (основная квота сообщений за месяц использована, но я всё равно помогаю!). "
            "Укажи, какая конструкция вызвала вопрос: `range()`, `%`, `//`, `while` или перевод систем счисления."
        )
    return (
        "Привет от Бобра Байта! Скидывай условие, свой код или шаг трассировки — "
        "разберёмся с алгоритмом, границами `range()` и тестами крепче плотины!"
    )


def ask_mascot(
    subject: str,
    message: str,
    topic_id: str | None = None,
    task_statement: str | None = None,
    lecture_segment_id: str | None = None,
    lite_mode: bool = False,
    external_ai_allowed: bool = True,
    user_name: str | None = None,
    has_image_or_document: bool = False,
    reserve_beta_chat=None,
    lecture_context: str | None = None,
    lecture_local_reply: str | None = None,
) -> dict[str, Any]:
    subj = subject if subject in MASCOT_META else "math"
    meta = MASCOT_META[subj]

    decision = input_decision(message)
    if decision:
        return {"mascot": meta["mascot"], "mascot_name": meta["mascot_name"],
                "reply": decision.reply, "cache_hit": False, "blocked_cheatsheet": False,
                "lite_mode": True, "safety_reason": decision.reason}

    # 1. Policy check: No cheatsheets!
    if is_cheatsheet_request(message):
        refusal = meta["cheatsheet_refusals"][len(message) % len(meta["cheatsheet_refusals"])]
        return {
            "mascot": meta["mascot"],
            "mascot_name": meta["mascot_name"],
            "reply": refusal,
            "cache_hit": False,
            "blocked_cheatsheet": True,
            "lite_mode": lite_mode,
        }

    # 2. Level-0 FAQ cache for lecture segment
    faq_answer = find_segment_faq(topic_id, lecture_segment_id, message)
    if faq_answer and not output_reason(faq_answer):
        return {
            "mascot": meta["mascot"],
            "mascot_name": meta["mascot_name"],
            "reply": faq_answer,
            "cache_hit": True,
            "blocked_cheatsheet": False,
            "lite_mode": lite_mode,
        }

    # R02: If external AI transmission of task text is prohibited, NEVER call external LLM with it!
    if not external_ai_allowed:
        return {
            "mascot": meta["mascot"],
            "mascot_name": meta["mascot_name"],
            "reply": lecture_local_reply if lecture_local_reply and not output_reason(lecture_local_reply) else "Для этого задания доступен разбор редактора. Открыть первый шаг.",
            "cache_hit": False,
            "blocked_cheatsheet": False,
            "lite_mode": True,
            "ai_context_restricted": True,
        }

    # 3. Anonymize & check foreign-API safety firewall (152-FZ + DeepSeek PII policy)
    extra_names = [p for p in str(user_name or "").split() if len(p) >= 3]
    user_prompt, safe_for_foreign, pii_markers = build_anonymized_math_prompt(
        message=message,
        task_statement="\n".join(v for v in (task_statement, lecture_context) if v),
        extra_names=extra_names,
        has_image_or_document=has_image_or_document,
    )

    # 4. LLM Gateway with Russian-contour priority when PII/photos cannot go to foreign API
    llm_reply: str | None = None
    primary_url = settings.LLM_BASE_URL
    fallback_url = settings.LLM_FALLBACK_BASE_URL
    primary_is_foreign = is_foreign_llm_url(primary_url)
    fallback_is_foreign = is_foreign_llm_url(fallback_url)

    def _can_call(url: str) -> bool:
        if not url:
            return False
        if is_foreign_llm_url(url) and not safe_for_foreign:
            return False
        return True

    if settings.BETA_MODE:
        if (settings.BETA_LLM_ENABLED and settings.BETA_RELEASE_READY and not settings.BETA_LOCAL_TEST
                and safe_for_foreign and not lite_mode and len(user_prompt) <= 4000
                and primary_url.rstrip("/") == "https://llm.api.cloud.yandex.net/v1"
                and reserve_beta_chat and reserve_beta_chat()):
            llm_reply = _send_chat(primary_url, settings.LLM_API_KEY, settings.LLM_MODEL,
                                   meta["system_prompt"], user_prompt)
    elif lite_mode and _can_call(fallback_url) and settings.LLM_FALLBACK_API_KEY:
        llm_reply = _call_openai_compat(
            fallback_url,
            settings.LLM_FALLBACK_API_KEY,
            settings.LLM_FALLBACK_MODEL,
            meta["system_prompt"],
            user_prompt,
        )
    elif primary_is_foreign and not safe_for_foreign:
        logger.info("Skipping foreign primary LLM due to PII/document firewall markers=%s", pii_markers)
        if _can_call(fallback_url) and settings.LLM_FALLBACK_API_KEY:
            llm_reply = _call_openai_compat(
                fallback_url,
                settings.LLM_FALLBACK_API_KEY,
                settings.LLM_FALLBACK_MODEL,
                meta["system_prompt"],
                user_prompt,
            )
    else:
        if _can_call(primary_url):
            llm_reply = _call_openai_compat(
                primary_url,
                settings.LLM_API_KEY,
                settings.LLM_MODEL,
                meta["system_prompt"],
                user_prompt,
            )
        if not llm_reply and _can_call(fallback_url) and not (fallback_is_foreign and not safe_for_foreign):
            llm_reply = _call_openai_compat(
                fallback_url,
                settings.LLM_FALLBACK_API_KEY,
                settings.LLM_FALLBACK_MODEL,
                meta["system_prompt"],
                user_prompt,
            )

    if llm_reply:
        reason = output_reason(llm_reply)
        if reason:
            return {"mascot": meta["mascot"], "mascot_name": meta["mascot_name"],
                    "reply": SAFE_FALLBACK, "cache_hit": False, "blocked_cheatsheet": False,
                    "lite_mode": True, "safety_reason": reason}
        return {
            "mascot": meta["mascot"],
            "mascot_name": meta["mascot_name"],
            "reply": llm_reply,
            "cache_hit": False,
            "blocked_cheatsheet": False,
            "lite_mode": lite_mode,
        }

    # 5. Deterministic built-in Russian tutor engine (no external API needed)
    return {
        "mascot": meta["mascot"],
        "mascot_name": meta["mascot_name"],
        "reply": _builtin_mascot_reply(
            subject=subj,
            message=message,
            topic_id=topic_id,
            task_statement=task_statement or lecture_context,
            lite_mode=lite_mode,
        ),
        "cache_hit": False,
        "blocked_cheatsheet": False,
        "lite_mode": lite_mode,
        "routing_reason": "local_fallback_pii_guard" if not safe_for_foreign else "local_fallback",
    }


def answer_site_assistant(message: str) -> dict[str, Any]:
    text = (message or "").lower()
    suggestions = [
        "Сколько стоит обучение?",
        "Как работает бесплатный пробный период?",
        "Как родителю следить за прогрессом?",
        "Позвать оператора",
    ]
    if wants_human_operator(text):
        return {
            "reply": (
                "Передал ваш запрос живому оператору! "
                "Мы ответим на указанный email или контакт в рабочее время. "
                "Пока ждёте, могу подсказать по тарифам, пробной теме или формату занятий."
            ),
            "needs_ticket": True,
            "suggestions": ["Сколько стоит обучение?", "Какие предметы есть?"],
        }
    if any(k in text for k in ["цен", "стои", "тариф", "оплат", "подпис", "рубл", "сбп", "бустер"]):
        return {
            "reply": (
                "Наши тарифы:\n"
                "• Математика или Информатика — **890 ₽/мес**\n"
                "• Комбо (Математика + Информатика) — **1 490 ₽/мес**\n"
                "• 3 месяца комбо (−10%) — **4 020 ₽**, год (−20%) — **14 300 ₽**\n"
                "• Пакет «Бустер» — **190 ₽** (+30 проверок ч.2 и +30 мин голоса).\n"
                "При оплате по СБП даём +15 бонусов, а бонусами можно оплатить до 15% заказа!"
            ),
            "needs_ticket": False,
            "suggestions": ["Как работает бесплатный пробный период?", "Есть ли скидка для двоих предметов?"],
        }
    if any(k in text for k in ["бесплат", "триал", "проб", "демо", "карт"]):
        return {
            "reply": (
                "Пробный доступ работает **без привязки карты**: "
                "входная диагностика, персональный план, **1 тема целиком** (лекция + задачи + контрольная) "
                "и **15 сообщений** репетиторам-маскотам — Коту Пифагору и Бобру Байту."
            ),
            "needs_ticket": False,
            "suggestions": ["Сколько стоит обучение?", "Как родителю следить за прогрессом?"],
        }
    if any(k in text for k in ["родит", "ребён", "ребен", "отчёт", "отчет", "контрол"]):
        return {
            "reply": (
                "У родителей отдельный кабинет! Привязка по коду приглашения ученика. "
                "Родитель видит прогресс по темам, точность, слабые места, статус подписки и может оплатить обучение — "
                "при этом личная переписка ученика с ИИ-репетитором остаётся приватной."
            ),
            "needs_ticket": False,
            "suggestions": ["Безопасность и 152-ФЗ", "Сколько стоит обучение?"],
        }
    if any(k in text for k in ["шпор", "шпаргал", "списать"]):
        return {
            "reply": (
                "Мы принципиально работаем **без шпор**: ИИ-репетиторы не выдают готовые ответы для списывания, "
                "а ведут по шагам с наводящими вопросами и ступенчатыми подсказками. "
                "Краткая памятка откроется только непосредственно перед экзаменом!"
            ),
            "needs_ticket": False,
            "suggestions": ["Какие предметы есть?", "Сколько стоит обучение?"],
        }
    if any(k in text for k in ["152", "данн", "безопас", "соглас", "пдн", "конфиденц"]):
        return {
            "reply": (
                "Мы соблюдаем 152-ФЗ: данные хранятся на серверах в РФ, при регистрации требуется согласие на обработку ПДн, "
                "а перед любым обращением к внешним LLM ФИО, email и телефоны автоматически обезличиваются."
            ),
            "needs_ticket": False,
            "suggestions": ["Как родителю следить за прогрессом?", "Позвать оператора"],
        }
    if any(k in text for k in ["предмет", "математ", "информат", "егэ", "огэ", "пифагор", "байт"]):
        return {
            "reply": (
                "Сейчас доступны **Математика** (ЕГЭ профиль/база и ОГЭ — Кот Пифагор) "
                "и **Информатика** (ЕГЭ и ОГЭ — Бобёр Байт). "
                "В каждой теме: интерактивная лекция, тренажёр с 3 подсказками, контрольная из 9 задач и интервальное повторение."
            ),
            "needs_ticket": False,
            "suggestions": ["Как работает бесплатный пробный период?", "Сколько стоит обучение?"],
        }
    if any(k in text for k in ["бонус", "реферал", "друг", "промо", "скидк"]):
        return {
            "reply": (
                "Бонусная программа:\n"
                "• +15 за регистрацию, +5 за лекцию, +2 за задачу без подсказок (+1 с подсказкой), +10 за контрольную;\n"
                "• +15 за пробник (от 50% верных, раз в день) и +15 за оплату через СБП;\n"
                "• Пригласи друга: +80 бонусов тебе и +80 другу после его первой оплаты.\n"
                "Бонусами можно оплатить до 15% стоимости тарифа."
            ),
            "needs_ticket": False,
            "suggestions": ["Сколько стоит обучение?", "Позвать оператора"],
        }
    return {
        "reply": (
            "Привет! Я помощник платформы «без Шпор» — подскажу по тарифам, "
            "пробному доступу, кабинету родителя и предметам (математика и информатика ЕГЭ/ОГЭ). "
            "Если нужен человек, просто напишите «Позвать оператора»."
        ),
        "needs_ticket": False,
        "suggestions": suggestions,
    }


def _heuristic_part2_review(
    subject: str,
    kim_number: str,
    statement: str,
    solution: str,
    max_points: int,
) -> tuple[None, str, str]:
    """Offline format-only review when no LLM provider is available (R03).

    Never assigns a numeric score or 'passed' verdict because mathematical correctness is NOT verified.
    """
    sol_l = solution.lower()
    has_odz = any(k in sol_l for k in ("одз", "> 0", "!= 0", "≠ 0", "не равно", "проверк", "t > 0", "t >= 0"))
    has_steps = len(solution.splitlines()) >= 2 or "=" in solution or "=>" in solution or "⇒" in solution
    has_answer = any(k in sol_l for k in ("ответ", "x =", "x=", "print(", "return"))
    bullets: list[str] = []
    if has_steps:
        bullets.append("- **Оформление шагов:** ✅ Есть последовательные строки / выкладки.")
    else:
        bullets.append("- **Оформление шагов:** ⚠️ Добавь промежуточные преобразования — эксперт оценивает ход мысли.")
    if has_odz or subject == "inf":
        bullets.append("- **Ограничения / условия:** ✅ В тексте упомянуты ограничения или проверка.")
    else:
        bullets.append("- **Ограничения / условия:** ⚠️ Убедись, что выписаны ОДЗ / ограничения области допустимых значений.")
    if has_answer:
        bullets.append("- **Финальный ответ:** ✅ Присутствует выделенный итог.")
    else:
        bullets.append("- **Финальный ответ:** ⚠️ Добавь явную строку «Ответ: …».")

    verdict = "Проверка правильности временно недоступна"
    criteria_md = (
        f"**Я могу проверить оформление. Правильность решения пока не проверена.** (КИМ №{kim_number}, макс. {max_points} б.)\n\n"
        + "\n".join(bullets)
        + "\n\n**Что произошло:** внешняя модель проверки сейчас недоступна, поэтому балл не выставлен "
        + "и лимит проверок **не списан**. Черновик сохранён — нажми «Проверить позже»."
    )
    return None, verdict, criteria_md


def check_part2_solution(
    subject: str,
    kim_number: str,
    statement: str,
    student_solution: str,
    max_points: int = 2,
    user_name: str | None = None,
    has_image_or_document: bool = False,
) -> dict[str, Any]:
    """Provide preliminary solution feedback, not official scoring or legal certification."""
    extra_names = [p for p in str(user_name or "").split() if len(p) >= 3]
    clean_stmt = anonymize_text((statement or "").strip(), extra_names=extra_names)
    clean_sol = anonymize_text((student_solution or "").strip(), extra_names=extra_names)
    _, safe_for_foreign, pii_markers = build_anonymized_math_prompt(
        message=student_solution or "",
        task_statement=statement or "",
        extra_names=extra_names,
        has_image_or_document=has_image_or_document,
    )
    max_pts = max(1, min(4, int(max_points or 2)))

    decision = input_decision(f"{statement}\n{student_solution}")
    if decision:
        return {"score": None, "max_points": max_pts, "verdict": "\u0411\u0435\u0437 \u043e\u0446\u0435\u043d\u043a\u0438",
                "criteria_md": decision.reply, "blocked_cheatsheet": False,
                "verification_status": "unavailable", "provider": "local-safety",
                "safety_reason": decision.reason}

    if is_cheatsheet_request(clean_sol) or is_cheatsheet_request(clean_stmt):
        meta = MASCOT_META.get(subject, MASCOT_META["math"])
        return {
            "score": None,
            "max_points": max_pts,
            "verdict": "Отклонено («без шпор»)",
            "criteria_md": meta["cheatsheet_refusals"][0],
            "blocked_cheatsheet": True,
            "verification_status": "rejected",
            "provider": "policy-filter",
        }

    if len(clean_sol) < 12:
        return {
            "score": None,
            "max_points": max_pts,
            "verdict": "Нужна попытка решения",
            "criteria_md": (
                "Пришли, пожалуйста, хотя бы короткую попытку решения (от 12 символов: выкладки, идею или код). "
                "Мы работаем **без шпор** и проверяем именно твой ход мысли!"
            ),
            "blocked_cheatsheet": False,
            "verification_status": "rejected",
            "provider": "policy-filter",
        }

    subj_label = "информатике" if subject == "inf" else "математике"
    sys_prompt = (
        f"Ты — учебный помощник по {subj_label}, не официальный эксперт. Твой отзыв предварительный и может быть ошибочным. "
        f"Проверь обезличенное решение ученика для задания КИМ №{kim_number} (максимум {max_pts} балл(а)). "
        "Формат ответа строго по пунктам:\n"
        f"1. Первая строка: `ОЦЕНКА: X/{max_pts}`\n"
        "2. Разбор по критериям (К1 ход решения, К2 обоснование/ОДЗ/краевые случаи/ответ).\n"
        "3. Конкретные ошибки или пробелы.\n"
        "4. Короткая рекомендация, как добрать максимум баллов.\n"
        "Не выдавай чужое готовое решение целиком — указывай на ошибки в решении ученика."
    )
    user_prompt = (
        f"Условие (КИМ №{kim_number}):\n{clean_stmt or '(условие не указано)'}\n\n"
        f"Решение ученика:\n{clean_sol}"
    )

    raw_reply: str | None = None
    provider = "offline-format-only"

    primary_url = settings.LLM_BASE_URL
    fallback_url = settings.LLM_FALLBACK_BASE_URL
    primary_allowed = bool(primary_url and (safe_for_foreign or not is_foreign_llm_url(primary_url)))
    fallback_allowed = bool(fallback_url and (safe_for_foreign or not is_foreign_llm_url(fallback_url)))

    if not primary_allowed and is_foreign_llm_url(primary_url):
        logger.info("Part2 check skipped foreign primary LLM due to PII/photo firewall markers=%s", pii_markers)

    # Primary LLM (only when allowed by data-residency firewall)
    if primary_allowed:
        raw_reply = _call_openai_compat(
            primary_url,
            settings.LLM_API_KEY,
            settings.LLM_MODEL,
            sys_prompt,
            user_prompt,
        )
        if raw_reply:
            provider = f"primary:{settings.LLM_MODEL}"

    # Fallback LLM (Russian contour preferred when photos/PII detected)
    if not raw_reply and fallback_allowed:
        raw_reply = _call_openai_compat(
            fallback_url,
            settings.LLM_FALLBACK_API_KEY,
            settings.LLM_FALLBACK_MODEL,
            sys_prompt,
            user_prompt,
        )
        if raw_reply:
            provider = f"fallback:{settings.LLM_FALLBACK_MODEL}"

    if raw_reply and output_reason(raw_reply):
        return {"score": None, "max_points": max_pts, "verdict": "\u0411\u0435\u0437 \u043e\u0446\u0435\u043d\u043a\u0438",
                "criteria_md": SAFE_FALLBACK, "blocked_cheatsheet": False,
                "verification_status": "unavailable", "provider": "local-safety",
                "safety_reason": output_reason(raw_reply)}
    if raw_reply:
        m = re.search(r"ОЦЕНКА\s*:\s*(\d+)\s*/\s*\d+", raw_reply, re.IGNORECASE)
        if m:
            score = max(0, min(max_pts, int(m.group(1))))
        else:
            score = None
        verdict = "Предварительный отзыв модели; не официальная оценка"
        return {
            "score": score,
            "max_points": max_pts,
            "verdict": verdict,
            "criteria_md": raw_reply,
            "blocked_cheatsheet": False,
            "verification_status": "model_feedback",
            "provider": provider,
        }

    score, verdict, criteria_md = _heuristic_part2_review(subject, kim_number, clean_stmt, clean_sol, max_pts)
    return {
        "score": score,
        "max_points": max_pts,
        "verdict": verdict,
        "criteria_md": criteria_md,
        "blocked_cheatsheet": False,
        "verification_status": "unavailable",
        "provider": "offline-format-only",
    }


def extract_text_from_image_b64(image_b64: str) -> tuple[str | None, str]:
    """Extract handwritten/printed text from a base64 image via Yandex Vision OCR.

    Accepts either raw base64 or a data URI (`data:image/jpeg;base64,...`).
    Enforces image format (jpeg/png/webp) and <= 5 MB decoded size.
    """
    import base64


    raw = (image_b64 or "").strip()
    if not raw:
        return None, "ocr-empty"

    mime = "JPEG"
    b64_data = raw
    if raw.startswith("data:"):
        m = re.match(r"^data:image/(jpeg|jpg|png|webp);base64,(.+)$", raw, re.IGNORECASE | re.DOTALL)
        if not m:
            return None, "ocr-invalid-format"
        fmt = m.group(1).lower()
        mime = "PNG" if fmt == "png" else ("WEBP" if fmt == "webp" else "JPEG")
        b64_data = m.group(2).strip()

    try:
        decoded = base64.b64decode(b64_data, validate=True)
    except Exception:
        return None, "ocr-invalid-base64"

    if len(decoded) > 5 * 1024 * 1024:
        return None, "ocr-too-large"
    actual = ("PNG" if decoded.startswith(b"\x89PNG\r\n\x1a\n") else
              "JPEG" if decoded.startswith(b"\xff\xd8\xff") else
              "WEBP" if decoded.startswith(b"RIFF") and decoded[8:12] == b"WEBP" else None)
    if actual is None or (raw.startswith("data:") and actual != mime):
        return None, "ocr-invalid-format"
    mime = actual

    if settings.BETA_MODE:
        if settings.BETA_LOCAL_TEST:
            return None, "ocr-disabled-beta"
        try:
            with httpx.Client(timeout=11, trust_env=False) as client:
                result = client.post("http://tools:8001/ocr", content=decoded)
                result.raise_for_status()
                text = result.json()["text"]
                if not isinstance(text, str) or len(text) > 6000:
                    return None, "ocr-invalid-response"
                return text.strip() or None, "ocr-local"
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return None, "ocr-unavailable"

    api_key = settings.YANDEX_TTS_API_KEY or settings.LLM_FALLBACK_API_KEY
    folder_id = settings.YANDEX_FOLDER_ID
    if not (api_key and folder_id):
        return None, "ocr-unconfigured"

    url = "https://ocr.api.cloud.yandex.net/ocr/v1/recognizeText"
    headers = {
        "Authorization": f"Api-Key {api_key}",
        "x-folder-id": folder_id,
        "x-data-logging-enabled": "false",
        "Content-Type": "application/json",
    }
    for model_name in ("handwritten", "page"):
        payload = {
            "mimeType": mime,
            "languageCodes": ["ru", "en"],
            "model": model_name,
            "content": b64_data,
        }
        try:
            with httpx.Client(timeout=20) as client:
                resp = client.post(url, headers=headers, json=payload)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                text_ann = data.get("result", {}).get("textAnnotation", {})
                full_text = (text_ann.get("fullText") or "").strip()
                if full_text:
                    return anonymize_text(full_text), f"yandex-ocr:{model_name}"
        except Exception as exc:
            logger.warning("Yandex OCR (%s) failed: %s", model_name, exc)
            continue

    return None, "ocr-unavailable"
