#!/usr/bin/env python3
"""Пред-озвучка (прогрев кэша TTS) для интерактивных лекций «без Шпор».

Примеры:
  python scripts/precache_tts.py --dry-run
  python scripts/precache_tts.py --dry-run --all
  python scripts/precache_tts.py --url http://95.105.7.135:8088
  python scripts/precache_tts.py --all
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

DEFAULT_INTRO_TOPICS = ["math-1", "inf-1", "oge-math-1", "oge-inf-1"]


def _load_lectures() -> dict[str, dict[str, Any]]:
    from app.lectures import LECTURES

    return LECTURES


def _http_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    timeout: int = 45,
) -> tuple[int, dict[str, str], bytes]:
    req_headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_headers, resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read()
        resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return exc.code, resp_headers, body


def _collect_segments(
    lectures: dict[str, dict[str, Any]],
    topic_ids: list[str],
) -> list[tuple[str, str, str, str]]:
    items: list[tuple[str, str, str, str]] = []
    for tid in topic_ids:
        lec = lectures.get(tid)
        if not lec:
            print(f"[WARN] Тема не найдена в LECTURES: {tid}", file=sys.stderr)
            continue
        mascot = str(lec.get("mascot") or ("bayt" if "inf" in tid else "pifagor"))
        for idx, seg in enumerate(lec.get("segments") or [], start=1):
            seg_id = str(seg.get("id") or f"{tid}-s{idx}")
            text = str(seg.get("speech") or seg.get("text") or "").strip()
            if not text:
                continue
            items.append((tid, seg_id, mascot, text))
    return items


def _warm_remote(base_url: str, items: list[tuple[str, str, str, str]]) -> int:
    base = base_url.rstrip("/")
    login_url = f"{base}/api/auth/demo-login"
    status, _, body = _http_json(login_url, {"role": "student"}, timeout=20)
    if status != 200:
        print(f"[ERR] demo-login -> HTTP {status}: {body.decode('utf-8', 'replace')}", file=sys.stderr)
        return 1
    data = json.loads(body.decode("utf-8"))
    token = data.get("access_token") or data.get("token")
    if not token:
        print("[ERR] demo-login не вернул access_token", file=sys.stderr)
        return 1

    auth_headers = {"Authorization": f"Bearer {token}"}
    tts_url = f"{base}/api/tts"
    ok_count = 0
    hits = 0
    misses = 0
    errors = 0
    total_bytes = 0

    for tid, seg_id, mascot, text in items:
        status, headers, raw = _http_json(
            tts_url,
            {"text": text, "mascot": mascot},
            headers=auth_headers,
            timeout=60,
        )
        cache_state = headers.get("x-tts-cache", "?")
        voice = headers.get("x-tts-voice", "?")
        if status == 200 and len(raw) > 100:
            ok_count += 1
            total_bytes += len(raw)
            if cache_state.upper() == "HIT":
                hits += 1
            elif cache_state.upper() == "MISS":
                misses += 1
            print(f"[OK] {tid} / {seg_id} ({mascot}/{voice}) -> HTTP 200 {cache_state} {len(raw)}B")
        else:
            errors += 1
            detail = raw.decode("utf-8", "replace")[:240]
            print(f"[ERR] {tid} / {seg_id} -> HTTP {status}: {detail}", file=sys.stderr)

    print(
        f"\nИтого (remote): {ok_count}/{len(items)} OK, HIT={hits}, MISS={misses}, "
        f"ERR={errors}, размер={total_bytes / 1024:.1f} KB"
    )
    return 0 if errors == 0 else 2


def _warm_local(items: list[tuple[str, str, str, str]]) -> int:
    from app.tts_service import synthesize_speech

    ok_count = 0
    hits = 0
    misses = 0
    errors = 0
    total_bytes = 0

    for tid, seg_id, mascot, text in items:
        try:
            audio, _mime, is_hit, voice = synthesize_speech(text, mascot=mascot)
            ok_count += 1
            total_bytes += len(audio)
            if is_hit:
                hits += 1
            else:
                misses += 1
            tag = "HIT" if is_hit else "MISS"
            print(f"[OK] {tid} / {seg_id} ({mascot}/{voice}) -> {tag} {len(audio)}B")
        except Exception as exc:
            errors += 1
            print(f"[ERR] {tid} / {seg_id} -> {exc}", file=sys.stderr)

    print(
        f"\nИтого (local): {ok_count}/{len(items)} OK, HIT={hits}, MISS={misses}, "
        f"ERR={errors}, размер={total_bytes / 1024:.1f} KB"
    )
    return 0 if errors == 0 else 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Пред-озвучка сегментов лекций (кэш TTS)")
    parser.add_argument(
        "--url",
        default="",
        help="Базовый URL API сервера (например, http://95.105.7.135:8088). Если не указан — синтезирует локально через app.tts_service.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Озвучить все темы из LECTURES (по умолчанию только 4 бесплатные вводные).",
    )
    parser.add_argument(
        "--topics",
        default="",
        help="Явный список тем через запятую (переопределяет --all).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Только показать список сегментов и объём символов без запросов в TTS API.",
    )
    args = parser.parse_args()

    lectures = _load_lectures()
    if args.topics.strip():
        topic_ids = [t.strip() for t in args.topics.split(",") if t.strip()]
    elif args.all:
        topic_ids = list(lectures.keys())
    else:
        topic_ids = list(DEFAULT_INTRO_TOPICS)

    items = _collect_segments(lectures, topic_ids)
    total_chars = sum(len(text) for _, _, _, text in items)
    print(f"Тем: {len(topic_ids)} · Сегментов: {len(items)} · Символов (до нормализации): {total_chars}")

    if args.dry_run:
        for tid, seg_id, mascot, text in items:
            print(f"  - {tid} / {seg_id} ({mascot}, {len(text)} симв.)")
        return 0

    if not items:
        print("[WARN] Нет сегментов для озвучки.")
        return 0

    if args.url.strip():
        return _warm_remote(args.url.strip(), items)
    return _warm_local(items)


if __name__ == "__main__":
    raise SystemExit(main())
