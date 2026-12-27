#!/usr/bin/env python3
"""Strict validator for Stage 2 editorial rewrite batches (all 52 lectures / 484 segments).

Usage:
  python backend/scripts/verify_editorial_batch.py --batch 01
  python backend/scripts/verify_editorial_batch.py --all
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BACKEND = REPO / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

RAW_DUMP = Path(
    r"C:\Users\Ivano\.gemini\antigravity\brain\cbe13229-7099-4acc-8ec6-cc97151bbcc1\scratch\raw_lectures_484.json"
)

BATCH_TOPICS: dict[str, list[str]] = {
    "01": ["math-1", "math-2", "math-3", "math-4"],
    "02": ["math-5", "math-6", "math-7", "math-8"],
    "03": ["math-9", "math-10", "math-11", "math-12"],
    "04": ["math-13", "math-14", "inf-1", "inf-2"],
    "05": ["inf-3", "inf-4", "inf-5", "inf-6"],
    "06": ["inf-7", "inf-8", "inf-9", "inf-10"],
    "07": ["inf-11", "inf-12", "inf-13", "inf-14"],
    "08": ["oge-math-1", "oge-math-2", "oge-math-3", "oge-math-4"],
    "09": ["oge-math-5", "oge-math-6", "oge-math-7", "oge-math-8"],
    "10": ["oge-math-9", "oge-math-10", "oge-math-11", "oge-math-12"],
    "11": ["oge-inf-1", "oge-inf-2", "oge-inf-3", "oge-inf-4"],
    "12": ["oge-inf-5", "oge-inf-6", "oge-inf-7", "oge-inf-8"],
    "13": ["oge-inf-9", "oge-inf-10", "oge-inf-11", "oge-inf-12"],
}

BANNED_PHRASES: list[str] = [
    "проверь знак",
    "сверь с формулой",
    "сверь промежуточный шаг",
    "подставь числа",
    "шаг 1 (на что обратить внимание)",
    "шаг 1: перечитай условие",
    "проверь, не потерян ли знак",
    "чаще всего ошибаются в знаке, порядке действий",
    "по аналогии с примером:",
    "итоговое значение по шагам:",
    "пошаговый итог по блоку",
    "повторная подсказка: перепроверь",
    "полный разбор: подставь",
]

REQUIRED_STR_MIN = {
    "plain_explanation": 45,
    "why_formula": 45,
    "concrete_example": 35,
    "typical_mistake": 40,
    "mistake_reason": 40,
    "step_hint": 30,
    "explanation": 45,
}


def _load_raw_segments() -> dict[str, dict]:
    if RAW_DUMP.is_file():
        return json.loads(RAW_DUMP.read_text(encoding="utf-8"))
    # Fallback live stub load
    cfg = types.ModuleType("app.config")
    cfg.settings = types.SimpleNamespace(PUBLICATION_MODE="development")
    sys.modules["app.config"] = cfg
    sys.modules["httpx"] = types.ModuleType("httpx")
    for m in ("sqlalchemy", "sqlalchemy.orm", "app.models", "app.database"):
        mod = types.ModuleType(m)
        mod.desc = mod.func = mod.or_ = mod.select = lambda *a, **k: None
        mod.Session = object
        for nm in ("AuditEvent", "ContentDependency", "ContentItem", "ContentPermission", "ContentRelease", "ContentReview", "ContentVersion", "RightsBasis", "Task", "Topic", "utcnow"):
            setattr(mod, nm, object)
        sys.modules[m] = mod
    import app.lectures as lec_mod
    out: dict[str, dict] = {}
    for tid, lec in lec_mod.LECTURES.items():
        out[tid] = {"segments": lec.get("segments") or []}
    return out


def _check_non_spoiling(seg_id: str, step_hint: str, ans: str, errors: list[str]) -> None:
    a = str(ans or "").strip()
    if not a:
        return
    sh_low = step_hint.lower()
    a_low = a.lower()
    if re.search(r"ответ\s*[:—-]?\s*" + re.escape(a_low) + r"(?:\b|$)", sh_low):
        errors.append(f"{seg_id}: step_hint reveals answer via 'ответ {a}'")
    if len(a) >= 2:
        if re.search(r"=\s*`?" + re.escape(a_low) + r"`?\s*[.!?)]*$", sh_low):
            errors.append(f"{seg_id}: step_hint ends with '= {a}' (spoils answer)")


def _check_no_banned(seg_id: str, field_name: str, text: str, errors: list[str]) -> None:
    low = text.lower()
    for bp in BANNED_PHRASES:
        if bp in low:
            errors.append(f"{seg_id}.{field_name}: contains banned boilerplate '{bp}'")


def verify_batch(batch_num: str, raw: dict[str, dict], data: dict[str, dict] | None = None) -> tuple[int, list[str]]:
    topics = BATCH_TOPICS.get(batch_num)
    if not topics:
        return 0, [f"Unknown batch number: {batch_num}"]
    errors: list[str] = []
    if data is None:
        mod_name = f"app.editorial.batch_{batch_num}"
        try:
            mod = importlib.import_module(mod_name)
        except Exception as exc:
            return 0, [f"Failed to import {mod_name}: {exc}"]
        data = getattr(mod, f"BATCH_{batch_num}", None)
        if not isinstance(data, dict):
            return 0, [f"{mod_name} does not export dict BATCH_{batch_num}"]

    expected_segs: dict[str, dict] = {}
    for tid in topics:
        t_obj = raw.get(tid)
        if not t_obj:
            errors.append(f"Topic {tid} missing in raw lecture dump")
            continue
        for seg in t_obj.get("segments") or []:
            sid = str(seg.get("id") or "")
            if sid:
                expected_segs[sid] = seg

    missing = sorted(set(expected_segs) - set(data))
    extra = sorted(set(data) - set(expected_segs))
    for sid in missing:
        errors.append(f"MISSING segment: {sid}")
    for sid in extra:
        errors.append(f"EXTRA unknown segment: {sid}")

    checked = 0
    for sid, seg in expected_segs.items():
        ed = data.get(sid)
        if not isinstance(ed, dict):
            continue
        checked += 1
        chk = seg.get("check") or {}
        orig_q = str(chk.get("q") or "").strip()
        orig_ans = str(chk.get("answer") or "").strip()

        vals_for_distinct: dict[str, str] = {}
        for fld, min_len in REQUIRED_STR_MIN.items():
            v = ed.get(fld)
            if not isinstance(v, str) or len(v.strip()) < min_len:
                errors.append(f"{sid}.{fld}: must be str >= {min_len} chars (got {len(v.strip()) if isinstance(v, str) else type(v).__name__})")
                continue
            v_s = v.strip()
            _check_no_banned(sid, fld, v_s, errors)
            if fld != "concrete_example":
                vals_for_distinct[fld] = v_s

        # Pairwise distinctness
        items = list(vals_for_distinct.items())
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                if items[i][1].lower() == items[j][1].lower():
                    errors.append(f"{sid}: {items[i][0]} and {items[j][0]} are identical")

        # intermediate_steps list
        steps = ed.get("intermediate_steps")
        if not isinstance(steps, list) or len(steps) < 3:
            errors.append(f"{sid}.intermediate_steps: must be list with >= 3 items")
        else:
            for si, st in enumerate(steps):
                if not isinstance(st, str) or len(st.strip()) < 15:
                    errors.append(f"{sid}.intermediate_steps[{si}]: must be str >= 15 chars")
                else:
                    _check_no_banned(sid, f"intermediate_steps[{si}]", st, errors)

        # non-spoiling step_hint
        sh = ed.get("step_hint")
        if isinstance(sh, str):
            _check_non_spoiling(sid, sh, orig_ans, errors)

        # transfer task
        tr = ed.get("transfer")
        if not isinstance(tr, dict):
            errors.append(f"{sid}.transfer: must be dict")
        else:
            for tf in ("q", "answer", "answer_type", "step_hint", "explanation"):
                tv = tr.get(tf)
                if not isinstance(tv, str) or not tv.strip():
                    errors.append(f"{sid}.transfer.{tf}: must be non-empty str")
                else:
                    _check_no_banned(sid, f"transfer.{tf}", tv, errors)
            if isinstance(tr.get("q"), str) and orig_q and tr["q"].strip().lower() == orig_q.lower():
                errors.append(f"{sid}.transfer.q: must differ from original check.q")
            if isinstance(tr.get("step_hint"), str) and isinstance(tr.get("answer"), str):
                _check_non_spoiling(f"{sid}.transfer", tr["step_hint"], tr["answer"], errors)

    return checked, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", help="Batch ID 01..13")
    parser.add_argument("--all", action="store_true", help="Verify all 13 batches + merged LECTURES")
    args = parser.parse_args()
    raw = _load_raw_segments()

    if args.all:
        total_checked = 0
        all_errors: list[str] = []
        for b in sorted(BATCH_TOPICS):
            cnt, errs = verify_batch(b, raw)
            total_checked += cnt
            if errs:
                print(f"[FAIL] batch_{b}: {cnt} segs, {len(errs)} errors")
                all_errors.extend(errs[:10])
            else:
                print(f"[PASS] batch_{b}: {cnt} segs, 0 errors")
        print(f"Total verified segments: {total_checked}/484, total errors reported: {len(all_errors)}")
        if all_errors:
            for e in all_errors[:40]:
                print("  ERR:", e)
            return 1
        return 0

    if not args.batch:
        print("Specify --batch XX or --all", file=sys.stderr)
        return 2
    b_id = args.batch.zfill(2)
    cnt, errs = verify_batch(b_id, raw)
    if errs:
        print(f"[FAIL] batch_{b_id}: {cnt} segs, {len(errs)} errors")
        for e in errs[:40]:
            print("  ERR:", e)
        return 1
    print(f"[PASS] batch_{b_id}: {cnt} segs, 0 errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
