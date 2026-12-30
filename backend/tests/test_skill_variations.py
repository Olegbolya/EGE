"""Independent finite checks for the student practice set v2."""

from functools import lru_cache
from itertools import product, permutations, combinations
from math import cos, radians, log, isqrt
from fractions import Fraction
import re

from app import skill_bank, check_bank
from app.seed import TOPICS_SEED


def games():
    def targets(n, moves):
        return [n - d for d in moves if n >= d]

    @lru_cache(None)
    def win(n, moves):
        return any(not win(y, moves) for y in targets(n, moves))

    def wins(n, moves):
        return [n - y for y in targets(n, moves) if not win(y, moves)]

    tape = (2, 5)
    tokens = (1, 3, 4)

    def finishes(n):
        return any(not targets(y, tape) for y in targets(n, tape))

    @lru_cache(None)
    def piles(x, y):
        return [
            (i, d)
            for i in [0, 1]
            for d in [1, 2]
            if (x, y)[i] >= d and not piles(x - d * (i == 0), y - d * (i == 1))
        ]

    def board(x):
        return [x + 3, x + 8] + ([2 * x] if x % 2 == 0 else [])

    def one(x):
        return max(board(x)) >= 40

    def forcing(x):
        return [y for y in board(x) if y < 40 and not one(y) and all(one(z) for z in board(y))]

    assert len(wins(10, tape)) == len(wins(6, tokens)) == len(forcing(17)) == 1
    assert len([d for i, d in piles(3, 7) if i == 1]) == 1
    return [
        wins(10, tape)[0],
        sum(not win(n, tape) for n in range(2, 16)),
        sum(all(finishes(z) for z in targets(y, tape)) for y in targets(13, tape)),
        wins(6, tokens)[0],
        next(n for n in range(11, 21) if not win(n, tokens)),
        sum(len(wins(n, tokens)) >= 2 for n in range(1, 21)),
        len(piles(4, 6)),
        sum(not piles(5, n) for n in range(1, 21)),
        next(d for i, d in piles(3, 7) if i == 1),
        sum(map(one, range(1, 40))),
        sum(not one(x) and bool(forcing(x)) for x in range(1, 40)),
        forcing(17)[0],
    ]


def solutions(n):
    z = range(-100, 201)
    pos = range(1, 201)
    bits = list(product([0, 1], repeat=n))

    def solve(test):
        candidates = [x for x in z if test(x)]
        assert len(candidates) == 1
        return candidates[0]

    def route(s):
        return int(s == 0) if s <= 0 else route(s - 1) + route(s - 2)

    def fact(m):
        return len(list(permutations(range(m))))

    def calls(m):
        return calls(m - 1) + calls(m - 1) if m else 1

    def rec(m):
        return 2 if not m else 3 * rec(m - 1)

    yield "math", [
        (
            solve(lambda c: 49 - 7 * (n + 7) + c == 0),
            solve(lambda b: b < 0 and b * b == 4 * n * n),
            sum([9, n, n, 3]),
        ),
        (
            int(((100 * n + 1) ** 3 - (100 * n - 1) ** 3 - 20000) / 20000),
            max(x for x in z if (n - x) * (x + 1) >= 0),
            min(x * x - 2 * n * x for x in range(3)),
        ),
        (
            next(x for x in pos if 2 * 3**x == 2 * 3**n),
            next(x for x in pos if x * x == n * n),
            sum(x > n and log(x - n, 2) <= n for x in pos),
        ),
        (4 * n + 2 * 6, solve(lambda x: x + 20 * n == 180), 4 * isqrt((3 * n) ** 2 + (4 * n) ** 2)),
        (
            sum(x + y == n + 1 for x, y in product(range(1, 7), repeat=2)),
            100 * Fraction(n, 20),
            sum(any(b) for b in bits),
        ),
        (
            12 * next(x for x in pos if 6 * x * x == 6 * n * n),
            solve(lambda x: Fraction(x, 3) == 7 * n),
            (2 * n) ** 2 // 4,
        ),
        (len(range(1, n)), round(2 * n * cos(radians(120 + 360 * n))), 1 + n**2),
        (
            solve(lambda y: 4 * n + 2 * y == 0),
            solve(lambda x: x - 3 == 2 * n),
            sum((x + 2 * y) ** 2 for x, y in zip((n, 1), (1, -2))),
        ),
        (
            solve(lambda x: x + 5 * n == 12 * n),
            next(x for x in pos if Fraction(1, x) + Fraction(1, 2 * n) == Fraction(1, n)),
            next(x for x in pos if 10 * n + x == 30 * n),
        ),
        (
            solve(lambda x: 12 * x == 12 * n),
            next(x for x in pos if 2 * x * x == 2 * n * n),
            max(x for x in pos if n * x + 80 <= 159),
        ),
        (
            solve(lambda k: 3 * k - (k - 2) == 2 * n + 2),
            solve(lambda y: y * 2 == n * 6),
            solve(lambda y: 2 * n - y == 1),
        ),
        (
            sum(k % 2 == 0 for k in range(2 * n + 1)),
            min(x for x in pos if x > n),
            max(k for k in range(4 * n) if k % 4 == 1),
        ),
        (121 * n - 100 * n, next(x for x in range(1000) if 6 * x == 600 * n), 1000 * n + 50 * n - 800),
        (
            solve(lambda x: 3 * (x - n) == 0),
            sum(n * n > x * x for x in z),
            sum(x for x in z if len({x, n}) == 1),
        ),
    ]
    yield "oge-math", [
        (8 * (1 - Fraction(n, 8)), 4**n // 2 ** (n + 1), 100 * n - 110 * n * 9 // 10),
        (
            solve(lambda x: 4 * (x - n) == 2 * x + 6),
            max(x for x in z if (x - n) * (x + 2) == 0) + 2,
            next(x * y for x, y in product(range(20), repeat=2) if x + y == 3 * n and x - y == n),
        ),
        (
            solve(lambda x: 90 + x + 8 * n == 180),
            isqrt((5 * n) ** 2 + (12 * n) ** 2),
            solve(lambda x: 2 * x + n == 5 * n),
        ),
        (solve(lambda d: 7 + 3 * d == 7 + 3 * n), sum(range(1, 4 * n, 2)), [3, 6, 12, 24, 48, 96][n - 1]),
        (
            sorted([17, n, 0, n + 2, 20])[2],
            solve(lambda x: x + 1 + 4 == 3 * n),
            sum(5 for x in range(1, 21) if x <= n),
        ),
        (
            min(x for x in z if -3 * x < -3 * n),
            sum(x >= -2 and 2 * x < 2 * n for x in z),
            max(x for x in z if (x + 1) * (x - n) <= 0),
        ),
        (
            solve(lambda x: 3 * x - 3 * n == 0),
            min(z, key=lambda x: (x + n) ** 2 - 7),
            next(2 * x for x in z if 2 * x == x + n),
        ),
        (9 * 10 * n // 5 + 32, solve(lambda h: 14 * h == 14 * n), sum([n] * 120)),
        (sum(5 for x in range(1, n + 1)), (n - (-1)) ** 2 + (5 - 2) ** 2, 4 * (n * 2) // 2),
        (
            max(x for x in pos if x + 4 > n and x + n > 4 and x < n + 4),
            solve(lambda x: 2 * (x + 1) == 4 * n),
            len({a for a in range(10*n+1, 180) for b in range(10*n+1, 180) if 180-a-b > 10*n}),
        ),
        (
            solve(lambda x: x * 120 + (10 - x) * 70 == 700 + 50 * n),
            solve(lambda x: x * 7 + x * 11 == 18 * n),
            solve(lambda x: (x + 2) * n + x * 3 == 2 * n + n * (n + 3)),
        ),
        (
            solve(lambda x: x != n and x * x - n * n == 20 * (x - n)),
            min(x for x in z if x**4 == n**4) * max(x for x in z if x**4 == n**4),
            solve(lambda x: (x - n) ** 2 == (x - n - 4) ** 2),
        ),
    ]
    yield "inf", [
        (list(range(1, 3 * n, 3))[-1], len(range(2 * n, 0, -2)), len(list(product(range(n), range(3))))),
        (
            int("1" + str(n), 8),
            next(p for p in pos if p > 2 and int("12", p) == n + 2),
            bin(2**n - 2).count("1"),
        ),
        (
            sum(x and not y for x, y, *_ in bits),
            sum(not x or y for x, y, *_ in bits),
            sum(b.count(0) == 1 for b in bits),
        ),
        ((2**n - 2).bit_length(), 8000 * n * 16 // 8, 3 * n * 1024 * 8 // 3),
        (rec(n), calls(n), route(n)),
        (2 * len(range(1, 3 * n)), len(list(product(range(n), range(2)))), 16 - sum([n, 4])),
        None,
        (len(list(permutations(range(n), 2))), sum(b[0] == b[-1] == 1 for b in bits), fact(n - 1)),
        (
            sum(i % 2 == i % 3 == 0 for i in range(1, 6 * n + 1)),
            (16 + n) & 7,
            sum((i & 3) == 0 for i in range(8 * n)),
        ),
        (sum(b[:2] == (0, 1) for b in bits), len("0" * n + "1111"), (2**n - 3).bit_length()),
        (
            int(bin(n) + "01", 2),
            int(bin(2 * n + 1)[:-1], 2),
            int("".join("1" if c == "0" else "0" for c in bin(2**n + 1)[2:]), 2),
        ),
        (
            sum(2**n % i == 0 for i in pos),
            sum(i % 2 == 0 for i in range(1, 2 * n)),
            sum(range(3, 3 * n + 1, 3)),
        ),
        (
            len(re.findall("(?=АА)", "А" * n)),
            ("АБА" * n).count("БА"),
            max(map(len, ("X" * n + "Y" + "X" * (n + 2)).split("Y"))),
        ),
        (
            max(
                len(c)
                for k in range(n + 5)
                for c in combinations([2] * n + [5] * 4, k)
                if sum(c) <= 2 * n + 6
            ),
            sum([3 * n, 0, 0, 0, 0]),
            max(x + y for x, y in combinations(range(1, 2 * n + 1), 2) if (x + y) % 2 == 0),
        ),
    ]
    yield "oge-inf", [
        (len(("a" * (7 * n)).encode("utf-16le")), 10 * n * 8 // 10, len((" " + "a" * n).encode("utf-16le"))),
        (
            max(x for x in z if not x >= 3 * n),
            sum(1 < x <= n + 2 for x in pos),
            sum(not (x < n or x > 2 * n) for x in range(1, 21)),
        ),
        (len(range(n, 4 * n, n - 1)), len(bin(2**n + 3)) - 2, fact(n)),
        (solve(lambda x: n + x == 4 * n), len(list(product(range(n), range(3)))), n + 7 - n - (n - 1)),
        ((n + 2) * 3 + 2, solve(lambda x: 4 * x - 3 == 4 * n - 3), len(range(10, 10 + 3 * n, 3))),
        (
            solve(lambda x: 192 + 2 + x == 194 + n),
            ("lab.example/" + "a." * n + "txt").count("."),
            sum(i < 256 for i in range(247 + n, 261)),
        ),
        (
            len(set(range(5 * n)) | set(range(4 * n, 8 * n))),
            len(set(range(6 * n)) & set(range(3 * n, 10 * n))),
            len(set(range(5 * n)) - set(range(n + 2))),
        ),
        (
            re.findall("0|10|11", "10011" * n).count("10"),
            len(re.findall("00|01|1", "100" * n)),
            len(("01" * n + "00")[:-2]),
        ),
        (
            sum(len(str(x)) == 2 for x in range(1, 11 + n)),
            len([x for x in range(1, n + 1)]),
            len((["d"] * n)[:-2] + ["f"]),
        ),
        (sum(range(1, n + 1)), list(range(2, 20))[n], sum([n, 0, 3 * n, 4 * n]) // 4),
        (
            len(range(5, 5 * n + 1, 5)),
            max(i for i in [2 * n, 2 * n - 1, 3, 4 * n, 1] if i % 2),
            sum(abs(i) for i in [-n, 0, n, -n - 2, 3 * n] if i < 0),
        ),
        (
            len(set(range(n + 1)) | set(range(n, -1, -1))),
            sum(i not in (0, n - 1) and j not in (0, 4) for i, j in product(range(n), range(5))),
            sum(x > n and x != n + 2 for x in range(1, 2 * n + 1)),
        ),
    ]


def test_new_answers_and_shapes():
    from app.content_migration_p33 import detect_legacy_cat_d
    expected = {}
    for n in range(3, 7):
        for prefix, rows in solutions(n):
            for i, keys in enumerate(rows, 1):
                if keys:
                    for kind, key in enumerate(keys):
                        seed = 3 + 3 * ((n - 3 - 2 * kind) % 4) + kind
                        expected[f"{prefix}-{i}", seed] = str(key)
    expected.update({("inf-7", j): str(key) for j, key in enumerate(games(), 3)})
    seen = {
        x["norm_hash"]
        for topic in TOPICS_SEED
        for bank in (skill_bank.archived_variants, check_bank.variants)
        for x in bank(topic)
    }
    for t in TOPICS_SEED:
        shapes = set()
        for row in skill_bank.variants(t):
            ref = (t["id"], row["seed_value"])
            assert expected.pop(ref) == row["answer"], ref
            assert not detect_legacy_cat_d(row["statement_md"] + row["solution_md"]), ref
            assert row["norm_hash"] not in seen
            seen.add(row["norm_hash"])
            shapes.add(re.sub(r"\d+", "#", row["statement_md"]))
        assert len(shapes) >= (12 if t["id"] == "inf-7" else 3)
    assert not expected


def test_games_upgrade(monkeypatch):
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import Session
    from app.config import settings
    from app.database import Base
    from app.models import Task, Topic
    from app.content_governance import is_task_publishable, register_task_governance

    monkeypatch.setattr(settings, "PUBLICATION_MODE", "development")
    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        topic = next(t for t in TOPICS_SEED if t["id"] == "inf-7")
        with Session(engine) as db:
            db.add(Topic(**topic))
            db.flush()
            for i, data in enumerate(skill_bank.archived_variants(topic), 888):
                row = Task(id=i, **data)
                db.add(row)
                db.flush()
                register_task_governance(db, row)
            db.commit()
            for _ in range(2):
                skill_bank.seed_skills(db, [topic])
                db.commit()
            rows = list(db.scalars(select(Task).order_by(Task.id)))
            assert len(rows) == 24
            assert rows[11].id == 899 and rows[11].answer == "14"
            for row in rows:
                assert is_task_publishable(db, row, channel="free_practice")[0] == (row.id > 899)
                assert not is_task_publishable(db, row, mode="commercial", channel="free_practice")[0]
    finally:
        engine.dispose()
