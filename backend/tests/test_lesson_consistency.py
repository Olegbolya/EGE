"""Cross-check published fields. Independent mathematical keys live in the two bank suites."""
import re
from fractions import Fraction

from app import check_bank, skill_bank
from app.helpers import evaluate_typed_answer
from app.lectures import LECTURES
from app.seed import TOPICS_SEED


def test_lesson_checks_and_explicit_conclusions():
    seen = set()
    for lecture in LECTURES.values():
        for segment in lecture["segments"]:
            sid = segment["id"]
            assert sid not in seen
            seen.add(sid)
            assert segment["speech"].strip() and segment["formula_or_code"].strip(), sid
            check = segment["check"]
            for q in (check, check["transfer"]):
                assert q["q"].strip() and q["explanation"].strip(), sid
                key = str(q["answer"])
                for variant in key.split("|"):
                    assert evaluate_typed_answer(variant, key, q["answer_type"])["ok"], sid
                if q["answer_type"] in {"integer", "decimal", "exact_fraction"}:
                    values = {Fraction(x.replace(",", ".").replace("−", "-")) for x in key.split("|")}
                    assert len(values) == 1, (sid, key)
                    conclusion = re.search(r"ответ\s*:\s*([−-]?\d+(?:[.,/]\d+)?)\s*[.!]?$",
                                           q["explanation"].strip(), re.I)
                    if conclusion:
                        number = conclusion[1].replace(",", ".").replace("−", "-")
                        assert Fraction(number) in values, (sid, number, key)
    assert len(seen) == 484


def test_solutions_print_the_checked_answer():
    for topic in TOPICS_SEED:
        for bank in (skill_bank, check_bank):
            for row in bank.variants(topic):
                reasoning, answer = row["solution_md"].rsplit(" Ответ: ", 1)
                assert reasoning.strip() and answer == row["answer"] + ".", row["family_id"]


def test_quick_lesson_reference_answers():
    from app.quick_lessons import QUICK

    # Independent reference calculations for the four tracks, in topic order.
    expected = {
        "math": [-7, 14//2, 5**2+4, 15, Fraction(7, 8), 36*4//3, 13-5,
                 10, 180//3, 900//180, (3-9)//(5-2), 4, 600*80//100, 100//4],
        "inf": [len(range(1, 13, 3)), int("11010", 2), 3, 32*4//8, 4*2**3, 3,
                16, 2*3**2, 13 & 6, 3, int("100101", 2), 2, 4, 23-10],
        "oge-math": [Fraction(3, 4)-Fraction(1, 6), 5, 180-104, 20-6*3, Fraction(3, 10),
                     -3, 11-6, 60//12, 6*5//2, 2, 18*40//60, 3],
        "oge-inf": [len("Да, нет")*2, 4, int("132", 4), 4+3+2, (29+7)//4, 3,
                    45+32-12, len("ВАБА"), 2, 4+5-2, 3, 1+5],
    }
    assert {f"{track}-{i}": str(key) for track, keys in expected.items()
            for i, key in enumerate(keys, 1)} == {k: v.answer for k, v in QUICK.items()}
