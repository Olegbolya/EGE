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
    ("²", " в квадрате "),
    ("³", " в кубе "),
    ("√", " корень из "),
    ("π", " пи "),
    ("α", " альфа "),
    ("·", " умножить на "),
    ("×", " умножить на "),
    ("−", " минус "),
)


def normalize_speech_text(text: str) -> str:
    s = _TAG_RE.sub(" ", text or "")
    s = _MD_RE.sub("", s)
    for src, dst in _MATH_REPLACEMENTS:
        s = s.replace(src, dst)
    s = _WS_RE.sub(" ", s).strip()
    return s[:1500]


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
    norm = normalize_speech_text(text)
    if not norm:
        raise RuntimeError("Empty speech text")

    voice = settings.YANDEX_TTS_VOICE_INF if mascot == "bayt" else settings.YANDEX_TTS_VOICE_MATH
    cache_dir = Path(settings.MEDIA_DIR) / "tts"
    digest = hashlib.sha256(f"v3:{voice}:{norm}".encode("utf-8")).hexdigest()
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

    payload = {
        "model": "livetts",
        "text": norm,
        "outputAudioSpec": {
            "containerAudio": {
                "containerAudioType": "MP3",
            }
        },
        "loudnessNormalizationType": "LUFS",
        "hints": [{"voice": voice}],
    }

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(YANDEX_TTS_V3_URL, headers=headers, json=payload)
        if resp.status_code >= 400:
            body_preview = resp.text[:400]
            logger.warning("Yandex TTS v3 error HTTP %s (voice=%s): %s", resp.status_code, voice, body_preview)
            resp.raise_for_status()
        audio = _extract_v3_mp3(resp.text)

    if len(audio) < 100:
        raise RuntimeError(f"Yandex TTS v3 returned unexpectedly small audio ({len(audio)} bytes)")

    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(".mp3.tmp")
    tmp_path.write_bytes(audio)
    tmp_path.replace(cache_path)
    return audio, "audio/mpeg", False, voice
