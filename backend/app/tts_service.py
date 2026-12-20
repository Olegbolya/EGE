from __future__ import annotations

import base64
import hashlib
import json
import logging
import re
from pathlib import Path

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

YANDEX_TTS_V3_URL = "https://tts.api.cloud.yandex.net/tts/v3/utteranceSynthesis"

VOICE_STYLE_PRESETS: dict[str, tuple[str | None, float]] = {
    "denis": ("casual", 1.06),
    "vasily": ("support", 1.06),
}

_TAG_RE = re.compile(r"<[^>]+>")
_MD_RE = re.compile(r"(\*\*|__|\*|`|~~)")
_WS_RE = re.compile(r"\s+")

_MATH_REPLACEMENTS = (
    ("≠", " не равно "),
    ("≤", " меньше или равно "),
    ("≥", " больше или равно "),
    ("⇒", " следовательно "),
    ("→", " следовательно "),
    ("⇔", " тогда и только тогда "),
    ("±", " плюс минус "),
    ("²", " в квадрате "),
    ("³", " в кубе "),
    ("√", " корень из "),
    ("π", " пи "),
    ("α", " альфа "),
    ("β", " бета "),
    ("∈", " принадлежит "),
    ("∞", " бесконечность "),
    ("∪", " объединение "),
    ("∩", " пересечение "),
    ("⊥", " перпендикулярно "),
    ("△", " треугольник "),
    ("∠", " угол "),
    ("½", " одна вторая "),
    ("₀", " ноль "),
    ("₁", " один "),
    ("₂", " два "),
    ("₃", " три "),
    ("₄", " четыре "),
    ("·", " умножить на "),
    ("×", " умножить на "),
    ("−", " минус "),
)

_MATH_COMBOS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])ax(?=\s|²|в\s+квадрате|$|[+\-=,;.)])", re.IGNORECASE), "а икс"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])bx(?=\s|$|[+\-=,;.)])", re.IGNORECASE), "бэ икс"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])4ac(?![A-Za-zА-Яа-яЁё])", re.IGNORECASE), "четыре а цэ"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])2a(?![A-Za-zА-Яа-яЁё])", re.IGNORECASE), "два а"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])x₁,₂"), "икс один и два"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])x₁"), "икс один"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])x₂"), "икс два"),
]

_MATH_LETTERS: dict[str, str] = {
    "D": "дискримин+ант",
    "S": "эс",
    "V": "вэ",
    "P": "пэ",
    "R": "эр",
    "a": "а",
    "b": "бэ",
    "c": "цэ",
    "d": "дэ",
    "x": "икс",
    "y": "игрек",
    "k": "ка",
    "n": "эн",
    "m": "эм",
    "q": "ку",
    "r": "эр",
    "h": "аш",
    "t": "тэ",
}

_MATH_LETTER_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(rf"(?<![A-Za-zА-Яа-яЁё]){re.escape(ch)}(?![A-Za-zА-Яа-яЁё])"), repl)
    for ch, repl in _MATH_LETTERS.items()
]

_TERM_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\brange\s*\(\s*\)", re.IGNORECASE), "рэйндж"),
    (re.compile(r"\brange\b", re.IGNORECASE), "рэйндж"),
    (re.compile(r"\bpython\b", re.IGNORECASE), "Пит+он"),
    (re.compile(r"\bwhile\b", re.IGNORECASE), "вайл"),
    (re.compile(r"\blru_cache\b", re.IGNORECASE), "эл эр у кэш"),
    (re.compile(r"\bbin\s*\(\s*\)", re.IGNORECASE), "бин"),
    (re.compile(r"\bbin\b", re.IGNORECASE), "бин"),
    (re.compile(r"\bint\s*\(\s*\)", re.IGNORECASE), "инт"),
    (re.compile(r"\bprint\s*\(\s*\)", re.IGNORECASE), "принт"),
    (re.compile(r"\bsin\b", re.IGNORECASE), "с+инус"),
    (re.compile(r"\bcos\b", re.IGNORECASE), "к+осинус"),
    (re.compile(r"\btg\b", re.IGNORECASE), "т+ангенс"),
    (re.compile(r"\blog\b", re.IGNORECASE), "логар+ифм"),
    (re.compile(r"\bctg\b", re.IGNORECASE), "кот+ангенс"),
    (re.compile(r"\bmin\b", re.IGNORECASE), "м+инимум"),
    (re.compile(r"\bmax\b", re.IGNORECASE), "м+аксимум"),
    (re.compile(r"\bfor\b", re.IGNORECASE), "фор"),
    (re.compile(r"\bif\b", re.IGNORECASE), "иф"),
    (re.compile(r"\band\b", re.IGNORECASE), "энд"),
    (re.compile(r"\bor\b", re.IGNORECASE), "ор"),
    (re.compile(r"\blen\s*\(\s*\)", re.IGNORECASE), "лэн"),
    (re.compile(r"\blen\b", re.IGNORECASE), "лэн"),
    (re.compile(r"\bsum\s*\(\s*\)", re.IGNORECASE), "сам"),
    (re.compile(r"\bsum\b", re.IGNORECASE), "сам"),
    (re.compile(r"\binput\s*\(\s*\)", re.IGNORECASE), "инпут"),
    (re.compile(r"\binput\b", re.IGNORECASE), "инпут"),
    (re.compile(r"\bNone\b"), "нан"),
    (re.compile(r"\bTrue\b"), "тру"),
    (re.compile(r"\bFalse\b"), "фолс"),
]

_STRESS_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b" + stem, re.IGNORECASE), stressed)
    for stem, stressed in (
        ("дискриминант", "дискримин+ант"),
        ("логарифм", "логар+ифм"),
        ("коэффициент", "коэффици+ент"),
        ("гипотенуз", "гипотен+уз"),
        ("катет", "к+атет"),
        ("экстремум", "экстр+емум"),
        ("стереометри", "стереом+етри"),
        ("планиметри", "планим+етри"),
        ("тригонометри", "тригоном+етри"),
        ("асимптот", "асимпт+от"),
        ("рекурси", "рек+урси"),
        ("итераци", "итер+аци"),
        ("импликаци", "имплик+аци"),
        ("эквивалентн", "эквивал+ентн"),
        ("кодировк", "кодир+овк"),
        ("трассировк", "трассир+овк"),
        ("прогресси", "прогр+есси"),
        ("знаменател", "знамен+ател"),
        ("числител", "числ+ител"),
        ("неравенств", "нер+авенств"),
        ("уравнени", "уравн+ени"),
        ("производн", "произв+одн"),
        ("параметр", "пар+аметр"),
        ("пирамид", "пирам+ид"),
        ("цилиндр", "цил+индр"),
        ("вероятност", "веро+ятност"),
        ("медиан", "меди+ан"),
        ("двоичн", "дво+ичн"),
        ("шестнадцатеричн", "шестнадцатер+ичн"),
    )
]


def normalize_speech_text(text: str, mascot: str = "pifagor") -> str:
    s = _TAG_RE.sub(" ", text or "")
    s = _MD_RE.sub("", s)
    for src, dst in _MATH_REPLACEMENTS:
        s = s.replace(src, dst)
    for pat, repl in _TERM_PATTERNS:
        s = pat.sub(repl, s)
    if mascot == "pifagor":
        for pat, repl in _MATH_COMBOS:
            s = pat.sub(repl, s)
        for pat, repl in _MATH_LETTER_PATTERNS:
            s = pat.sub(repl, s)
    for pat, repl in _STRESS_PATTERNS:
        s = pat.sub(repl, s)
    s = _WS_RE.sub(" ", s).strip()
    return s[:2500]


def _split_text_chunks(text: str, max_len: int = 190) -> list[str]:
    text = text.strip()
    if len(text) <= max_len:
        return [text] if text else []

    sentences = [p.strip() for p in re.split(r"(?<=[.!?…;])\s+", text) if p.strip()]
    chunks: list[str] = []
    cur = ""
    for sent in sentences:
        if len(sent) > max_len:
            if cur:
                chunks.append(cur)
                cur = ""
            parts = [p.strip() for p in re.split(r"(?<=,)\s+", sent) if p.strip()]
            sub = ""
            for part in parts:
                if len(part) > max_len:
                    if sub:
                        chunks.append(sub)
                        sub = ""
                    for word in part.split():
                        if not sub:
                            sub = word
                        elif len(sub) + 1 + len(word) <= max_len:
                            sub = f"{sub} {word}"
                        else:
                            chunks.append(sub)
                            sub = word
                elif not sub:
                    sub = part
                elif len(sub) + 1 + len(part) <= max_len:
                    sub = f"{sub} {part}"
                else:
                    chunks.append(sub)
                    sub = part
            if sub:
                chunks.append(sub)
        elif not cur:
            cur = sent
        elif len(cur) + 1 + len(sent) <= max_len:
            cur = f"{cur} {sent}"
        else:
            chunks.append(cur)
            cur = sent
    if cur:
        chunks.append(cur)
    return chunks


def _extract_v3_mp3(raw_text: str) -> bytes:
    chunks: list[bytes] = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        b64 = ((obj.get("result") or {}).get("audioChunk") or {}).get("data")
        if b64:
            chunks.append(base64.b64decode(b64))
    return b"".join(chunks)


def synthesize_speech(text: str, mascot: str = "pifagor") -> tuple[bytes, str, bool, str]:
    norm = normalize_speech_text(text, mascot=mascot)
    if not norm:
        raise RuntimeError("Empty speech text")

    voice = settings.YANDEX_TTS_VOICE_INF if mascot == "bayt" else settings.YANDEX_TTS_VOICE_MATH
    role, speed = VOICE_STYLE_PRESETS.get(voice, (None, 1.05))
    cache_dir = Path(settings.MEDIA_DIR) / "tts"
    digest = hashlib.sha256(f"v3ru:{voice}:{role}:{speed}:{norm}".encode("utf-8")).hexdigest()
    cache_path = cache_dir / f"{digest}.mp3"

    if cache_path.is_file() and cache_path.stat().st_size > 100:
        return cache_path.read_bytes(), "audio/mpeg", True, voice

    api_key = (settings.YANDEX_TTS_API_KEY or settings.LLM_FALLBACK_API_KEY).strip()
    if not api_key:
        raise RuntimeError("Yandex TTS API key not configured")

    headers = {
        "Authorization": f"Api-Key {api_key}",
        "Content-Type": "application/json",
    }
    if settings.YANDEX_FOLDER_ID.strip():
        headers["x-folder-id"] = settings.YANDEX_FOLDER_ID.strip()

    hints: list[dict[str, object]] = [{"voice": voice}]
    if role:
        hints.append({"role": role})
    hints.append({"speed": speed})

    parts = _split_text_chunks(norm, max_len=190)
    mp3_parts: list[bytes] = []
    with httpx.Client(timeout=30.0) as client:
        for chunk_text in parts:
            payload = {
                "model": "livetts",
                "text": chunk_text,
                "outputAudioSpec": {
                    "containerAudio": {
                        "containerAudioType": "MP3",
                    }
                },
                "loudnessNormalizationType": "LUFS",
                "hints": hints,
            }
            resp = client.post(YANDEX_TTS_V3_URL, headers=headers, json=payload)
            if resp.status_code >= 400:
                body_preview = resp.text[:400]
                logger.warning("Yandex TTS v3 error HTTP %s (voice=%s, len=%s): %s", resp.status_code, voice, len(chunk_text), body_preview)
                resp.raise_for_status()
            part_audio = _extract_v3_mp3(resp.text)
            if part_audio:
                mp3_parts.append(part_audio)

    audio = b"".join(mp3_parts)

    if len(audio) < 100:
        raise RuntimeError(f"Yandex TTS v3 returned unexpectedly small audio ({len(audio)} bytes)")

    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(".mp3.tmp")
    tmp_path.write_bytes(audio)
    tmp_path.replace(cache_path)
    return audio, "audio/mpeg", False, voice
