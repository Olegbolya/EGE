from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess

from app.generators import generate_batch_for_topic
from app.generators_kim44 import geometry_review
from app.helpers import evaluate_task_answer, evaluate_typed_answer
from app.lectures import LECTURES
from app.models import Task
from app.quick_lessons import QUICK, preview
from app.topic_seeds import TOPIC_SEED_PREFIXES


def test_quick_coverage_and_no_release():
    assert set(QUICK) == set(LECTURES) == set(TOPIC_SEED_PREFIXES)
    for topic, brief in QUICK.items():
        segments = LECTURES[topic]["segments"]
        assert all(brief) and any(s.get("segment_role") == "worked_example" for s in segments)
        assert not preview(topic, segments, "commercial")
        assert not preview(topic, [{"withdrawn": True}], "development")
        draft = preview(topic, segments, "development")
        assert draft["rights_status"] == "unknown" and not draft["commercial_publish_allowed"]


def test_answer_formats_and_repetitions():
    rows = []
    for tid, prefix in TOPIC_SEED_PREFIXES.items():
        batch = generate_batch_for_topic(tid, seed_prefix=prefix)
        assert Counter(t["difficulty"] for t in batch) == {1: 5, 2: 4, 3: 3}
        for task in batch:
            assert not task["commercial_publish_allowed"]
            rows.append((task["statement_md"], task["answer"], task["answer_type"]))
        for s in LECTURES[tid]["segments"]:
            for q in (s["check"], s["check"]["transfer"]):
                rows.append((q["q"], q["answer"], q["answer_type"]))
        brief = QUICK[tid]
        rows.append((brief.question, brief.answer, "exact_fraction" if "/" in brief.answer else "integer"))
    assert len(set(q.strip() for q, _, _ in rows)) == len(rows)
    for q, expected, kind in rows:
        for alt in str(expected).split("|"):
            assert evaluate_typed_answer(alt, expected, kind)["ok"], (q, expected, kind)
    utils = Path(__file__).resolve().parents[2] / "site/app/modules/utils.js"
    if shutil.which("node") and utils.exists():
        script = utils.read_text() + """
import fs from 'node:fs';
for (const [q, expected, type] of JSON.parse(fs.readFileSync(0,'utf8'))) {
  for (const alt of String(expected).split('|')) {
    if (!checkTypedAnswer(alt,expected,type).ok) throw Error(q);
  }
}
"""
        subprocess.run(["node", "--input-type=module", "-e", script],
                       input=json.dumps(rows), text=True, check=True)


def test_sequences_and_specific_reasoning():
    for tid in ("oge-inf-6", "oge-math-10"):
        tasks = generate_batch_for_topic(tid, seed_prefix=TOPIC_SEED_PREFIXES[tid])
        codes = [t for t in tasks if t["answer_type"] == "digit_string"]
        assert len(codes) >= 9
        for t in codes:
            answer = t["answer"]
            legacy = Task(statement_md=t["statement_md"], answer=answer, answer_type="integer")
            assert evaluate_task_answer(answer, legacy)["ok"]
            assert not evaluate_task_answer(answer + ".0", legacy)["ok"]
            if tid == "oge-math-10":
                explanation = geometry_review(t["statement_md"], answer)
                assert explanation and "Неверно." in explanation and "Верно." in explanation
                assert not geometry_review(t["statement_md"], "000")


def test_late_level_has_independent_retry_budget():
    batch = generate_batch_for_topic("math-1", counts={1: 31, 3: 1}, seed_prefix=101)
    assert any(i["difficulty"] == 3 for i in batch)
