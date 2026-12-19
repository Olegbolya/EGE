#!/usr/bin/env python3
"""Blind A/B TTS voice test generator for «без Шпор» (Stage 1.3, docs/decisions/003-golos.md).

Usage:
  python scripts/ab_voice.py --dry-run
  python scripts/ab_voice.py --out-dir ./voice_ab --providers yandex,cloudru,elevenlabs,openai
"""
from __future__ import annotations

import argparse
import html
import json
import os
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import httpx  # type: ignore
except ImportError:  # pragma: no cover
    httpx = None

USD_TO_RUB = 83.45  # docs/decisions/003-golos.md (Dec 2026)

SAMPLE_EXCERPTS: list[dict[str, str]] = [
    {
        "id": "math-vieta",
        "title": "Математика: дискриминант и теорема Виета",
        "text": (
            "Мяу! В квадратном уравнении a x² + b x + c = 0 сначала выпиши коэффициенты со знаками. "
            "Не потеряй минус: дискриминант D = b² − 4ac, а по теореме Виета при a = 1 сумма корней "
            "равна −b, произведение равно c. Всегда проверяй корни подстановкой!"
        ),
    },
    {
        "id": "math-log-deriv",
        "title": "Математика: логарифмы, ОДЗ и производная",
        "text": (
            "В логарифмическом уравнении log₂(x − 3) = 4 первым делом фиксируем ОДЗ: x − 3 > 0. "
            "По определению логарифма x − 3 = 2⁴ = 16, значит x = 19. "
            "А для производной степени действует простое правило: (xⁿ)' = n · xⁿ⁻¹."
        ),
    },
    {
        "id": "inf-range",
        "title": "Информатика: ловушка range() и остаток %",
        "text": (
            "Привет от Бобра Байта! Функция range(start, stop, step) в Python всегда останавливается "
            "строго перед правой границей stop. Например, range(2, 10, 2) выдаст числа 2, 4, 6 и 8. "
            "И не путай целочисленное деление // с оператором остатка %!"
        ),
    },
    {
        "id": "inf-logic-bits",
        "title": "Информатика: таблицы истинности и биты",
        "text": (
            "В задании ЕГЭ номер 2 импликация a → b в Python удобно записывается как (a <= b). "
            "Помни: она ложна только при a = 1 и b = 0. "
            "А при кодировании паролей округление math.ceil(log2(M)) всегда идёт вверх, как и перевод в байты."
        ),
    },
    {
        "id": "inf-recursion",
        "title": "Информатика: рекурсия F(n) и динамика dp",
        "text": (
            "Чтобы не словить RecursionError в задании 16, вычисляй рекурсивную функцию F(n) снизу вверх. "
            "В задаче 23 заведи список dp, положи dp[start] = 1 и на каждом шаге прибавляй число способов "
            "к dp[x + 1] и dp[x * 2]. Алгоритм будет крепче плотины!"
        ),
    },
]


@dataclass(frozen=True)
class VoiceProvider:
    key: str
    label: str
    env_key: str
    rub_per_1m_chars: float
    note: str


VOICE_PROVIDERS: dict[str, VoiceProvider] = {
    "yandex": VoiceProvider(
        key="yandex",
        label="Yandex SpeechKit v3",
        env_key="YANDEX_SPEECHKIT_API_KEY",
        rub_per_1m_chars=650.0,
        note="РФ-контур, рубли, 152-ФЗ",
    ),
    "cloudru": VoiceProvider(
        key="cloudru",
        label="Cloud.ru SaluteSpeech",
        env_key="CLOUDRU_TTS_API_KEY",
        rub_per_1m_chars=415.0,
        note="Самый дешёвый облачный TTS в РФ",
    ),
    "elevenlabs": VoiceProvider(
        key="elevenlabs",
        label="ElevenLabs Flash v2.5",
        env_key="ELEVENLABS_API_KEY",
        rub_per_1m_chars=round(40.0 * USD_TO_RUB, 2),
        note="$40 / 1M симв., зарубежная оплата",
    ),
    "openai": VoiceProvider(
        key="openai",
        label="OpenAI gpt-4o-mini-tts",
        env_key="OPENAI_API_KEY",
        rub_per_1m_chars=round(15.0 * USD_TO_RUB, 2),
        note="~$15 / 1M симв., зарубежная оплата",
    ),
}

SLOTS = ["A", "B", "C", "D"]


def _synthesize_yandex(text: str, api_key: str, out_path: Path) -> None:
    if httpx is None:
        raise RuntimeError("Установите httpx для живого синтеза.")
    folder_id = os.getenv("YANDEX_FOLDER_ID", "")
    url = "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize"
    headers = {"Authorization": f"Api-Key {api_key}"}
    data = {
        "text": text,
        "lang": "ru-RU",
        "voice": os.getenv("YANDEX_TTS_VOICE", "filipp"),
        "format": "mp3",
    }
    if folder_id:
        data["folderId"] = folder_id
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, headers=headers, data=data)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)


def _synthesize_cloudru(text: str, api_key: str, out_path: Path) -> None:
    if httpx is None:
        raise RuntimeError("Установите httpx для живого синтеза.")
    url = os.getenv("CLOUDRU_TTS_URL", "https://smartspeech.sber.ru/rest/v1/text:synthesize")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/text",
    }
    params = {"format": "mp3", "voice": os.getenv("CLOUDRU_TTS_VOICE", "Bys_24000")}
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, headers=headers, params=params, content=text.encode("utf-8"))
        resp.raise_for_status()
        out_path.write_bytes(resp.content)


def _synthesize_elevenlabs(text: str, api_key: str, out_path: Path) -> None:
    if httpx is None:
        raise RuntimeError("Установите httpx для живого синтеза.")
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"}
    payload = {
        "text": text,
        "model_id": os.getenv("ELEVENLABS_MODEL_ID", "eleven_flash_v2_5"),
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)


def _synthesize_openai(text: str, api_key: str, out_path: Path) -> None:
    if httpx is None:
        raise RuntimeError("Установите httpx для живого синтеза.")
    url = os.getenv("OPENAI_TTS_URL", "https://api.openai.com/v1/audio/speech")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
        "voice": os.getenv("OPENAI_TTS_VOICE", "alloy"),
        "input": text,
        "response_format": "mp3",
    }
    with httpx.Client(timeout=45.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)


SYNTH_FN = {
    "yandex": _synthesize_yandex,
    "cloudru": _synthesize_cloudru,
    "elevenlabs": _synthesize_elevenlabs,
    "openai": _synthesize_openai,
}


def build_blind_mapping(provider_keys: list[str], seed: int) -> dict[str, str]:
    rng = random.Random(seed)
    shuffled = list(provider_keys)
    rng.shuffle(shuffled)
    return {SLOTS[i]: shuffled[i] for i in range(len(shuffled))}


def render_voting_html(slot_keys: list[str], samples: list[dict[str, str]]) -> str:
    cards: list[str] = []
    for idx, s in enumerate(samples, start=1):
        audio_rows = []
        for slot in slot_keys:
            fname = f"sample_{idx}_{slot}.mp3"
            audio_rows.append(
                f'<div class="slot">'
                f'<strong>Голос {slot}</strong>'
                f'<audio controls preload="none" src="{html.escape(fname)}"></audio>'
                f'<label><input type="radio" name="s{idx}" value="{slot}"> Лучший</label>'
                f'</div>'
            )
        cards.append(
            f'<section class="card">'
            f'<h2>Фрагмент {idx}: {html.escape(s["title"])}</h2>'
            f'<p class="excerpt">{html.escape(s["text"])}</p>'
            f'<div class="grid">{"".join(audio_rows)}</div>'
            f'</section>'
        )
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>Слепой A/B-тест голосов — без Шпор</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background:#0b1230; color:#eef2ff; margin:0; padding:24px; }}
    main {{ max-width:960px; margin:0 auto; }}
    h1 {{ margin-top:0; }}
    .card {{ background:#151f46; border:1px solid #2b3a72; border-radius:14px; padding:18px; margin-bottom:18px; }}
    .excerpt {{ color:#c7d2fe; line-height:1.5; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; }}
    .slot {{ background:#0f1736; padding:12px; border-radius:10px; display:flex; flex-direction:column; gap:8px; }}
    audio {{ width:100%; }}
    button {{ background:#c5f467; color:#0b1230; border:0; border-radius:10px; padding:12px 18px; font-weight:700; cursor:pointer; }}
    pre {{ background:#0f1736; padding:12px; border-radius:10px; overflow:auto; }}
  </style>
</head>
<body>
<main>
  <h1>Слепой A/B-тест голосов «без Шпор»</h1>
  <p>Послушайте каждый фрагмент, обращая внимание на ударения, естественность и «читку» формул/Python-терминов.</p>
  {"".join(cards)}
  <button id="exportBtn" type="button">Показать мои голоса (JSON)</button>
  <pre id="out" hidden></pre>
</main>
<script>
document.getElementById('exportBtn').addEventListener('click', () => {{
  const votes = {{}};
  for (let i = 1; i <= {len(samples)}; i++) {{
    const el = document.querySelector('input[name="s' + i + '"]:checked');
    votes['sample_' + i] = el ? el.value : null;
  }}
  const out = document.getElementById('out');
  out.textContent = JSON.stringify(votes, null, 2);
  out.hidden = false;
}});
</script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Слепой A/B-тест голосов TTS для «без Шпор»")
    parser.add_argument(
        "--providers",
        default="yandex,cloudru,elevenlabs,openai",
        help="Провайдеры через запятую (yandex,cloudru,elevenlabs,openai)",
    )
    parser.add_argument("--out-dir", default="voice_ab_out", help="Каталог для mp3 и HTML-страницы")
    parser.add_argument("--seed", type=int, default=42, help="Seed для слепого перемешивания A/B/C/D")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Показать тексты, точный подсчёт символов и оценку стоимости в ₽ без API-вызовов",
    )
    args = parser.parse_args(argv)

    provider_keys = [p.strip().lower() for p in args.providers.split(",") if p.strip()]
    invalid = [p for p in provider_keys if p not in VOICE_PROVIDERS]
    if invalid:
        print(f"Неизвестные провайдеры: {', '.join(invalid)}", file=sys.stderr)
        return 2
    if len(provider_keys) > len(SLOTS):
        print(f"Максимум {len(SLOTS)} провайдеров (слоты A/B/C/D).", file=sys.stderr)
        return 2

    total_chars = sum(len(s["text"]) for s in SAMPLE_EXCERPTS)
    print("=== Эталонные отрывки для слепого A/B-теста голосов («без Шпор») ===")
    for idx, s in enumerate(SAMPLE_EXCERPTS, start=1):
        print(f"{idx}. [{s['id']}] {s['title']} ({len(s['text'])} симв.)")
        print(f"   {s['text']}")
    print(f"\nИтого символов на 1 провайдера: {total_chars}")
    print(f"Оценка стоимости на {len(provider_keys)} провайдера(ов) (1 прогон теста + прогноз на полный курс 16M симв.):")

    total_test_rub = 0.0
    for key in provider_keys:
        vp = VOICE_PROVIDERS[key]
        test_cost = round(total_chars / 1_000_000.0 * vp.rub_per_1m_chars, 2)
        course_cost = round(16.0 * vp.rub_per_1m_chars, 0)
        total_test_rub += test_cost
        has_key = "OK" if os.getenv(vp.env_key) else f"нет {vp.env_key}"
        print(
            f"  - {vp.label}: {vp.rub_per_1m_chars:.2f} ₽/1М симв. | "
            f"тест ≈ {test_cost:.2f} ₽ | полный курс (16М) ≈ {course_cost:,.0f} ₽ | env: {has_key}"
        )
    print(f"Суммарная оценка A/B-теста: ≈ {total_test_rub:.2f} ₽")

    if args.dry_run:
        print("\n[dry-run] API-запросы не выполнялись, аудиофайлы не создавались.")
        return 0

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    mapping = build_blind_mapping(provider_keys, args.seed)
    generated = 0
    for slot, pkey in mapping.items():
        vp = VOICE_PROVIDERS[pkey]
        api_key = os.getenv(vp.env_key, "")
        if not api_key:
            print(f"[skip] {vp.label}: не задана переменная {vp.env_key}", file=sys.stderr)
            continue
        fn = SYNTH_FN[pkey]
        for idx, s in enumerate(SAMPLE_EXCERPTS, start=1):
            mp3_path = out_dir / f"sample_{idx}_{slot}.mp3"
            fn(s["text"], api_key, mp3_path)
            generated += 1
            print(f"Сохранено: {mp3_path}")

    html_path = out_dir / "vote.html"
    html_path.write_text(render_voting_html(list(mapping.keys()), SAMPLE_EXCERPTS), encoding="utf-8")
    # Save blind key separately so testers don't peek
    key_path = out_dir / "_blind_key_secret.json"
    key_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nГотово: {generated} аудиофайлов, страница голосования: {html_path}")
    print(f"Секретный ключ соответствия слотов: {key_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
