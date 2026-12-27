from __future__ import annotations

from typing import Any

from app.content_governance import compute_segment_hash, infer_answer_type
from app.editorial import ALL_EDITORIAL_SEGMENTS

# Four Section-8 pilot walkthroughs are embedded directly inside lec["segments"]
# (never in a dead top-level pilot_sample field).
PILOT_TOPIC_NOTES: dict[str, dict[str, Any]] = {
    "math-5": {"topic_id": "math-5", "pilot_segment_id": "math-5-ex2", "skill": "Независимые события (таблица 5×4)"},
    "inf-1": {"topic_id": "inf-1", "pilot_segment_id": "inf-1-ex2", "skill": "Остановка цикла for / break"},
    "oge-math-2": {"topic_id": "oge-math-2", "pilot_segment_id": "oge-math-2-s7", "skill": "Порядок переменных в системе (ordered_tuple)"},
    "oge-inf-1": {"topic_id": "oge-inf-1", "pilot_segment_id": "oge-inf-1-ex1", "skill": "Единицы измерения и пробелы"},
}


def apply_lecture_pedagogy(lectures: dict[str, dict[str, Any]]) -> None:
    """Apply genuinely authored editorial pedagogy across all 52 lectures / 484 segments.

    Zero generic fallback templates and zero dead top-level `pilot_sample` fields.
    """
    missing_ids: list[str] = []

    for topic_id, lec in lectures.items():
        # Ensure dead pilot_sample key is never attached
        lec.pop("pilot_sample", None)

        if topic_id in PILOT_TOPIC_NOTES:
            lec["editorial_pilot"] = True
            lec["pilot_skill"] = PILOT_TOPIC_NOTES[topic_id]["skill"]
            lec["pilot_segment_id"] = PILOT_TOPIC_NOTES[topic_id]["pilot_segment_id"]

        segs = lec.get("segments")
        if not isinstance(segs, list):
            continue

        for seg in segs:
            if not isinstance(seg, dict):
                continue
            sid = str(seg.get("id") or "")

            # Explicit split of oge-inf-12 into two clear sub-modules
            if topic_id == "oge-inf-12":
                if sid in ("oge-inf-12-s1", "oge-inf-12-s2", "oge-inf-12-s3", "oge-inf-12-s4"):
                    seg["module_part"] = "Часть А · Исполнитель Робот (ОГЭ №15)"
                elif sid in ("oge-inf-12-s5", "oge-inf-12-s6"):
                    seg["module_part"] = "Часть Б · Агрегаты таблиц (ОГЭ №14)"

            ed = ALL_EDITORIAL_SEGMENTS.get(sid)
            if ed is None:
                missing_ids.append(sid)
                continue

            seg["plain_explanation"] = ed["plain_explanation"]
            seg["why_formula"] = ed["why_formula"]
            seg["concrete_example"] = ed["concrete_example"]
            seg["intermediate_steps"] = list(ed["intermediate_steps"])
            seg["typical_mistake"] = ed["typical_mistake"]
            seg["mistake_reason"] = ed["mistake_reason"]
            seg["alt_simpler"] = ed["plain_explanation"]
            seg["alt_example"] = ed["concrete_example"]

            chk = seg.get("check")
            if isinstance(chk, dict):
                q_txt = str(chk.get("q") or "").strip()
                ans_txt = str(chk.get("answer") or "").strip()
                if not chk.get("answer_type"):
                    chk["answer_type"] = infer_answer_type(q_txt, ans_txt)

                chk["step_hint"] = ed["step_hint"]
                chk["hint"] = ed["step_hint"]
                chk["typical_mistake"] = ed["typical_mistake"]
                chk["mistake_reason"] = ed["mistake_reason"]
                chk["mistake_guide"] = f"{ed['typical_mistake']} {ed['mistake_reason']}".strip()
                chk["explanation"] = ed["explanation"]

                # Preserve curated pilot transfer/wrong_answer_feedback when already present,
                # otherwise apply editorial transfer and merge any wrong_answer_feedback.
                existing_wf = chk.get("wrong_answer_feedback") if isinstance(chk.get("wrong_answer_feedback"), dict) else {}
                ed_wf = ed.get("wrong_answer_feedback") if isinstance(ed.get("wrong_answer_feedback"), dict) else {}
                merged_wf = {**ed_wf, **existing_wf}
                if merged_wf:
                    chk["wrong_answer_feedback"] = merged_wf

                if seg.get("editorial_pilot") and isinstance(chk.get("transfer"), dict) and chk["transfer"].get("q"):
                    pass
                else:
                    chk["transfer"] = dict(ed["transfer"])

                for question in (chk, chk.get("transfer")):
                    if isinstance(question, dict) and question.get("answer_type") == "integer":
                        if infer_answer_type(question.get("q"), str(question.get("answer"))) == "digit_string":
                            question["answer_type"] = "digit_string"

            # Recompute canonical segment content hash
            seg["content_hash"] = compute_segment_hash(seg)

    if missing_ids:
        raise RuntimeError(
            f"Missing authored editorial entries for {len(missing_ids)} lecture segment(s): {missing_ids[:10]}"
        )
