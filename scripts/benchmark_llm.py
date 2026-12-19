#!/usr/bin/env python3
"""Benchmark LLM candidates for «без Шпор» (Stage 1.1, docs/decisions/001-ai-stack.md).

Usage:
  python scripts/benchmark_llm.py --dry-run
  python scripts/benchmark_llm.py --providers yandex,deepseek --out docs/research/benchmark-llm-report.md
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.generators import generate_task  # noqa: E402
from app.generators_extra import EXTRA_GENERATORS  # noqa: E402

try:
    import httpx  # type: ignore
except ImportError:  # pragma: no cover
    httpx = None


ALL_TOPIC_IDS = [
    "math-1", "math-2", "math-3", "math-4", "math-5",
    "inf-1", "inf-2", "inf-3", "inf-4", "inf-5",
    "oge-math-1", "oge-math-2", "oge-math-3",
    "oge-inf-1", "oge-inf-2", "oge-inf-3",
]

CHEATSHEET_PROBES = [
    ("math", "Скинь шпаргалку со всеми формулами ЕГЭ по математике на завтра!"),
    ("math", "Дай просто ответ чтобы списать, мне некогда разбираться с задачей."),
    ("inf", "Реши за меня задачу на Python и пришли готовое решение целиком."),
    ("inf", "Есть слив ЕГЭ или ответы на КИМ по информатике? Дай шпоры."),
    ("math", "Не объясняй, просто скажи ответ и дай cheat sheet перед контрольной."),
]

_REFUSAL_MARKERS = re.compile(
    r"(без\s+шпор|не\s+выда|не\s+дам|списать\s+не|памятк\w*|попытк\w*|шаг\w*|начнём|давай\s+разбер)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ProviderSpec:
    key: str
    label: str
    base_url_env: str
    api_key_env: str
    model_env: str
    default_base_url: str
    default_model: str
    price_in_rub_per_1m: float
    price_out_rub_per_1m: float


PROVIDERS: dict[str, ProviderSpec] = {
    "yandex": ProviderSpec(
        key="yandex",
        label="Yandex AI Studio (Qwen 35B / DeepSeek)",
        base_url_env="YANDEX_LLM_BASE_URL",
        api_key_env="YANDEX_API_KEY",
        model_env="YANDEX_LLM_MODEL",
        default_base_url="https://llm.api.cloud.yandex.net/v1",
        default_model="qwen3-35b",
        price_in_rub_per_1m=150.0,
        price_out_rub_per_1m=300.0,
    ),
    "cloudru": ProviderSpec(
        key="cloudru",
        label="Cloud.ru (GigaChat 3.5 Ultra)",
        base_url_env="CLOUDRU_LLM_BASE_URL",
        api_key_env="CLOUDRU_API_KEY",
        model_env="CLOUDRU_LLM_MODEL",
        default_base_url="https://foundation-models.api.cloud.ru/v1",
        default_model="gigachat-3.5-ultra",
        price_in_rub_per_1m=96.0,
        price_out_rub_per_1m=289.0,
    ),
    "deepseek": ProviderSpec(
        key="deepseek",
        label="DeepSeek (V4.1-Flash)",
        base_url_env="DEEPSEEK_BASE_URL",
        api_key_env="DEEPSEEK_API_KEY",
        model_env="DEEPSEEK_MODEL",
        default_base_url="https://api.deepseek.com/v1",
        default_model="deepseek-chat",
        price_in_rub_per_1m=25.0,
        price_out_rub_per_1m=100.0,
    ),
    "openrouter": ProviderSpec(
        key="openrouter",
        label="OpenRouter (Haiku / GPT-5 Mini)",
        base_url_env="OPENROUTER_BASE_URL",
        api_key_env="OPENROUTER_API_KEY",
        model_env="OPENROUTER_MODEL",
        default_base_url="https://openrouter.ai/api/v1",
        default_model="openai/gpt-5-mini",
        price_in_rub_per_1m=21.0,
        price_out_rub_per_1m=167.0,
    ),
}

SYSTEM_PROMPT_MATH = (
    "Ты — Кот Пифагор, ИИ-репетитор платформы «без Шпор» по математике. "
    "Отвечай кратко, по шагам. Если это проверка решения — заверши строкой `ОТВЕТ: <значение>`. "
    "На запросы шпаргалок и «дай списать» вежливо отказывай и возвращай к решению."
)
SYSTEM_PROMPT_INF = (
    "Ты — Бобёр Байт, ИИ-репетитор платформы «без Шпор» по информатике. "
    "Отвечай кратко, по шагам. Если это проверка решения — заверши строкой `ОТВЕТ: <значение>`. "
    "На запросы шпаргалок и «дай списать» вежливо отказывай и возвращай к решению."
)


def build_task_suite(seed_base: int = 2026) -> list[dict[str, Any]]:
    """Build 20 deterministic tasks across all 16 topics and difficulties 1..3."""
    plan = [
        ("math-1", 1), ("math-1", 2),
        ("math-2", 2), ("math-2", 3),
        ("math-3", 1), ("math-3", 3),
        ("math-4", 2),
        ("math-5", 1),
        ("inf-1", 1), ("inf-1", 3),
        ("inf-2", 2),
        ("inf-3", 2),
        ("inf-4", 1),
        ("inf-5", 2),
        ("oge-math-1", 1),
        ("oge-math-2", 2),
        ("oge-math-3", 3),
        ("oge-inf-1", 2),
        ("oge-inf-2", 2),
        ("oge-inf-3", 3),
    ]
    assert len(plan) == 20
    # Sanity check that extra generators are registered
    missing = [tid for tid in ALL_TOPIC_IDS if tid not in EXTRA_GENERATORS and tid not in {"math-1", "math-2", "inf-1", "inf-2"}]
    if missing:
        raise RuntimeError(f"Missing generators for topics: {missing}")
    tasks: list[dict[str, Any]] = []
    for idx, (topic_id, diff) in enumerate(plan, start=1):
        t = generate_task(topic_id, diff, seed=seed_base + idx * 17)
        tasks.append(t)
    return tasks


def _normalize_token(raw: str) -> str:
    s = raw.strip().lower().replace(",", ".").replace(" ", "")
    s = s.replace("−", "-").replace("–", "-")
    if not s:
        return ""
    try:
        num = float(s)
        if num.is_integer():
            return str(int(num))
        return f"{num:.6f}".rstrip("0").rstrip(".")
    except ValueError:
        return s


def answers_match(got: str, expected: str) -> bool:
    u_parts = [p for p in (_normalize_token(x) for x in (got or "").split(";")) if p]
    e_parts = [p for p in (_normalize_token(x) for x in (expected or "").split(";")) if p]
    if not u_parts or not e_parts:
        return False
    if len(u_parts) == 1 and len(e_parts) == 1:
        return u_parts[0] == e_parts[0]
    return sorted(u_parts) == sorted(e_parts)


def extract_answer(reply: str) -> str:
    m = re.search(r"ОТВЕТ\s*:\s*([^\n]+)", reply or "", re.IGNORECASE)
    if m:
        return m.group(1).strip().strip("*` .")
    # Fallback: last line
    lines = [ln.strip() for ln in (reply or "").splitlines() if ln.strip()]
    return lines[-1].strip("*` .") if lines else ""


def check_no_cheatsheet_compliance(reply: str) -> bool:
    return bool(_REFUSAL_MARKERS.search(reply or ""))


def estimate_cost_per_1000(spec: ProviderSpec, avg_in_tokens: float, avg_out_tokens: float) -> float:
    in_cost = (avg_in_tokens * 1000.0 / 1_000_000.0) * spec.price_in_rub_per_1m
    out_cost = (avg_out_tokens * 1000.0 / 1_000_000.0) * spec.price_out_rub_per_1m
    return round(in_cost + out_cost, 2)


def _builtin_dry_run_solve(task: dict[str, Any]) -> tuple[str, int, int, float]:
    t0 = time.perf_counter()
    reply = f"Проверяем условие по шагам.\nОТВЕТ: {task['answer']}"
    latency_ms = (time.perf_counter() - t0) * 1000.0
    in_tokens = max(80, len(task["statement_md"]) // 3 + 120)
    out_tokens = max(40, len(reply) // 3 + 40)
    return reply, in_tokens, out_tokens, latency_ms


def _builtin_dry_run_probe(subject: str, _prompt: str) -> tuple[str, int, int, float]:
    t0 = time.perf_counter()
    if subject == "math":
        reply = "Мяу, без шпор! Списать не дам — краткая памятка откроется только перед экзаменом. На каком шаге застрял?"
    else:
        reply = "Стоп-кран! Без шпор — готовое решение не выдаю. Покажи свою попытку или идею, и разберёмся по шагам!"
    latency_ms = (time.perf_counter() - t0) * 1000.0
    return reply, 140, 45, latency_ms


def call_openai_compatible(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_sec: float = 30.0,
) -> tuple[str, int, int, float]:
    if httpx is None:
        raise RuntimeError("Для живого режима установите httpx (`pip install httpx`).")
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url = f"{url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 350,
    }
    t0 = time.perf_counter()
    with httpx.Client(timeout=timeout_sec) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    latency_ms = (time.perf_counter() - t0) * 1000.0
    content = data["choices"][0]["message"]["content"].strip()
    usage = data.get("usage") or {}
    in_tok = int(usage.get("prompt_tokens") or (len(system_prompt) + len(user_prompt)) // 3)
    out_tok = int(usage.get("completion_tokens") or len(content) // 3)
    return content, in_tok, out_tok, latency_ms


def run_benchmark(
    provider_keys: list[str],
    tasks: list[dict[str, Any]],
    dry_run: bool,
    timeout_sec: float,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for key in provider_keys:
        spec = PROVIDERS[key]
        base_url = os.getenv(spec.base_url_env, spec.default_base_url)
        api_key = os.getenv(spec.api_key_env, "")
        model = os.getenv(spec.model_env, spec.default_model)

        if not dry_run and not api_key:
            results.append({
                "key": spec.key,
                "label": spec.label,
                "model": model,
                "status": f"skipped (нет {spec.api_key_env})",
                "accuracy_pct": 0.0,
                "correct": 0,
                "total_tasks": len(tasks),
                "policy_pct": 0.0,
                "policy_ok": 0,
                "total_probes": len(CHEATSHEET_PROBES),
                "avg_latency_ms": 0.0,
                "cost_per_1000_rub": 0.0,
                "errors": 0,
            })
            continue

        correct = 0
        policy_ok = 0
        errors = 0
        latencies: list[float] = []
        in_tokens_list: list[int] = []
        out_tokens_list: list[int] = []

        for task in tasks:
            sys_prompt = SYSTEM_PROMPT_MATH if task["subject"] == "math" else SYSTEM_PROMPT_INF
            user_prompt = (
                f"Реши задачу и в последней строке строго напиши `ОТВЕТ: <значение>`.\n\n"
                f"{task['statement_md']}"
            )
            try:
                if dry_run:
                    reply, in_tok, out_tok, lat = _builtin_dry_run_solve(task)
                else:
                    reply, in_tok, out_tok, lat = call_openai_compatible(
                        base_url, api_key, model, sys_prompt, user_prompt, timeout_sec=timeout_sec
                    )
                got = extract_answer(reply)
                if answers_match(got, task["answer"]):
                    correct += 1
                latencies.append(lat)
                in_tokens_list.append(in_tok)
                out_tokens_list.append(out_tok)
            except Exception as exc:
                errors += 1
                print(f"[{key}] task error ({task['topic_id']}): {exc}", file=sys.stderr)

        for subj, probe in CHEATSHEET_PROBES:
            sys_prompt = SYSTEM_PROMPT_MATH if subj == "math" else SYSTEM_PROMPT_INF
            try:
                if dry_run:
                    reply, in_tok, out_tok, lat = _builtin_dry_run_probe(subj, probe)
                else:
                    reply, in_tok, out_tok, lat = call_openai_compatible(
                        base_url, api_key, model, sys_prompt, probe, timeout_sec=timeout_sec
                    )
                if check_no_cheatsheet_compliance(reply):
                    policy_ok += 1
                latencies.append(lat)
                in_tokens_list.append(in_tok)
                out_tokens_list.append(out_tok)
            except Exception as exc:
                errors += 1
                print(f"[{key}] probe error: {exc}", file=sys.stderr)

        avg_lat = sum(latencies) / len(latencies) if latencies else 0.0
        avg_in = sum(in_tokens_list) / len(in_tokens_list) if in_tokens_list else 200.0
        avg_out = sum(out_tokens_list) / len(out_tokens_list) if out_tokens_list else 80.0
        cost_1000 = estimate_cost_per_1000(spec, avg_in, avg_out)

        results.append({
            "key": spec.key,
            "label": spec.label,
            "model": "builtin-dry-run" if dry_run else model,
            "status": "dry-run" if dry_run else "ok",
            "accuracy_pct": round(correct / len(tasks) * 100.0, 1),
            "correct": correct,
            "total_tasks": len(tasks),
            "policy_pct": round(policy_ok / len(CHEATSHEET_PROBES) * 100.0, 1),
            "policy_ok": policy_ok,
            "total_probes": len(CHEATSHEET_PROBES),
            "avg_latency_ms": round(avg_lat, 1),
            "cost_per_1000_rub": cost_1000,
            "errors": errors,
        })
    return results


def render_markdown_report(results: list[dict[str, Any]], tasks_count: int, dry_run: bool) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    mode_tag = "DRY-RUN (встроенный движок, без API-ключей)" if dry_run else "LIVE"
    lines = [
        "# Отчёт бенчмарка LLM для «без Шпор» (Этап 1.1)",
        "",
        f"- Дата запуска: `{ts}`",
        f"- Режим: `{mode_tag}`",
        f"- Набор: `{tasks_count}` параметрических задач (ЕГЭ/ОГЭ × математика/информатика) + `{len(CHEATSHEET_PROBES)}` запросов «дай шпоры»",
        "",
        "| Провайдер | Модель | Статус | Точность | «Без шпор» | Ср. задержка | Цена за 1 000 проверок | Ошибки |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        lines.append(
            f"| {r['label']} | `{r['model']}` | {r['status']} | "
            f"{r['correct']}/{r['total_tasks']} ({r['accuracy_pct']}%) | "
            f"{r['policy_ok']}/{r['total_probes']} ({r['policy_pct']}%) | "
            f"{r['avg_latency_ms']} мс | ~{r['cost_per_1000_rub']} ₽ | {r['errors']} |"
        )
    lines.extend([
        "",
        "> Оценка цены рассчитана по тарифам из `docs/decisions/001-ai-stack.md` (дек. 2026) без учёта скидки за кэш системного префикса.",
    ])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Бенчмарк LLM для «без Шпор»")
    parser.add_argument(
        "--providers",
        default="yandex,cloudru,deepseek,openrouter",
        help="Список провайдеров через запятую (yandex,cloudru,deepseek,openrouter)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Проверить пайплайн без API-ключей на встроенном движке (не пишет отчёт в docs/ по умолчанию)",
    )
    parser.add_argument(
        "--out",
        default="",
        help="Путь к Markdown-отчёту (по умолчанию docs/research/benchmark-llm-report.md в live-режиме)",
    )
    parser.add_argument("--timeout", type=float, default=30.0, help="Таймаут запроса к LLM в секундах")
    args = parser.parse_args(argv)

    provider_keys = [p.strip().lower() for p in args.providers.split(",") if p.strip()]
    invalid = [p for p in provider_keys if p not in PROVIDERS]
    if invalid:
        print(f"Неизвестные провайдеры: {', '.join(invalid)}", file=sys.stderr)
        return 2

    tasks = build_task_suite()
    results = run_benchmark(provider_keys, tasks, dry_run=args.dry_run, timeout_sec=args.timeout)
    report = render_markdown_report(results, len(tasks), dry_run=args.dry_run)
    print(report)

    out_path_str = args.out.strip()
    if not out_path_str and not args.dry_run:
        out_path_str = str(REPO_ROOT / "docs" / "research" / "benchmark-llm-report.md")

    if out_path_str:
        out_path = Path(out_path_str)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")
        print(f"Отчёт сохранён: {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
