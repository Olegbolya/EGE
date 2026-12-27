from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction
from typing import Any, Callable


def _fmt_num(x: Fraction | float | int) -> str:
    if isinstance(x, Fraction):
        if x.denominator == 1:
            return str(x.numerator)
        f = float(x)
    elif isinstance(x, int):
        return str(x)
    else:
        f = float(x)
    if abs(f - round(f)) < 1e-9:
        return str(int(round(f)))
    return f"{f:.6f}".rstrip("0").rstrip(".")


def _task(
    topic_id: str,
    subject: str,
    exam_type: str,
    kim_number: str,
    difficulty: int,
    statement_md: str,
    answer: str,
    solution_md: str,
    hints: list[str],
) -> dict[str, Any]:
    return {
        "topic_id": topic_id,
        "subject": subject,
        "exam_type": exam_type,
        "kim_number": kim_number,
        "difficulty": difficulty,
        "statement_md": statement_md,
        "answer": answer,
        "solution_md": solution_md,
        "hints": hints,
        "source": "generated",
        "license": "own",
        "is_active": True,
    }


_PYTHAG = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (6, 8, 10), (9, 12, 15)]


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-8 (Векторы на плоскости, КИМ 2)
# ---------------------------------------------------------------------------

def _gen_math8(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        mode = rng.choice(["dot", "len"])
        if mode == "dot":
            x1, y1 = rng.randint(-6, 8), rng.randint(-6, 8)
            x2, y2 = rng.randint(-6, 8), rng.randint(-6, 8)
            ans = x1 * x2 + y1 * y2
            statement = f"Даны векторы `a = ({x1}; {y1})` и `b = ({x2}; {y2})`. Найдите их **скалярное произведение** `a · b`."
            hints = [
                "Вспомни координатную формулу скалярного произведения: `a · b = x₁·x₂ + y₁·y₂`.",
                f"Перемножь первые координаты (`{x1}·{x2}`) и вторые (`{y1}·{y2}`), внимательно следя за знаками.",
                "Сложи два полученных произведения — это и будет ответ.",
            ]
            solution = f"`a · b = ({x1})·({x2}) + ({y1})·({y2}) = {x1 * x2} + ({y1 * y2}) = {ans}`.\nОтвет: **{ans}**."
        else:
            a, b, c = rng.choice(_PYTHAG)
            sx, sy = rng.choice([-1, 1]), rng.choice([-1, 1])
            dx, dy = sx * a, sy * b
            if rng.choice([True, False]):
                dx, dy = dy, dx
            ans = c
            statement = f"Найдите длину вектора `v = ({dx}; {dy})`."
            hints = [
                "Длина вектора считается по теореме Пифагора: `|v| = √(x² + y²)`.",
                "Минусы внутри квадрата исчезают: `(−a)² = a²`.",
                f"Посчитай `{dx * dx} + {dy * dy}` и извлеки квадратный корень.",
            ]
            solution = f"`|v| = √(({dx})² + ({dy})²) = √({dx * dx} + {dy * dy}) = √{c * c} = {ans}`.\nОтвет: **{ans}**."
        return _task("math-8", "math", "ege", "2", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        # Length of a + b or a - b resulting in a clean Pythagorean triple
        a, b, c = rng.choice(_PYTHAG)
        tx = a * rng.choice([-1, 1])
        ty = b * rng.choice([-1, 1])
        x1, y1 = rng.randint(-5, 6), rng.randint(-5, 6)
        op = rng.choice(["+", "−"])
        if op == "+":
            x2, y2 = tx - x1, ty - y1
        else:
            x2, y2 = x1 - tx, y1 - ty
        ans = c
        statement = f"Даны векторы `a = ({x1}; {y1})` и `b = ({x2}; {y2})`. Найдите длину вектора `a {op} b`."
        hints = [
            f"Сначала найди координаты результирующего вектора `v = a {op} b` поэлементно.",
            f"Первая координата: `{x1} {op} ({x2})`, вторая: `{y1} {op} ({y2})`.",
            "Затем вычисли длину `|v| = √(vₓ² + vᵧ²)`.",
        ]
        solution = (
            f"Находим вектор: `a {op} b = ({tx}; {ty})`.\n"
            f"Длина: `√(({tx})² + ({ty})²) = √{c * c} = {ans}`.\nОтвет: **{ans}**."
        )
        return _task("math-8", "math", "ege", "2", 2, statement, str(ans), solution, hints)

    # difficulty 3: perpendicular vectors a . b = 0 -> find missing coordinate
    x1 = rng.choice([-6, -4, -3, -2, 2, 3, 4, 6])
    y1 = rng.choice([-5, -3, -2, -1, 1, 2, 3, 5])
    # Choose k so y2 is integer: x1*x2 + y1*y2 = 0 => pick x2 = -y1*m, y2 = x1*m
    m = rng.choice([-3, -2, -1, 1, 2, 3])
    x2 = -y1 * m
    y2 = x1 * m
    ans = y2
    statement = (
        f"Даны векторы `a = ({x1}; {y1})` и `b = ({x2}; y₀)`. "
        "Найдите значение `y₀`, при котором векторы `a` и `b` **перпендикулярны**."
    )
    hints = [
        "Какому числу равно скалярное произведение двух перпендикулярных векторов?",
        f"Составь уравнение: `{x1} · ({x2}) + ({y1}) · y₀ = 0`.",
        f"Перенеси `{x1 * x2}` в правую часть со сменой знака и раздели на `{y1}`.",
    ]
    solution = (
        f"Условие перпендикулярности: `a · b = 0`.\n"
        f"`{x1}·({x2}) + ({y1})·y₀ = 0` ⇒ `{y1}·y₀ = {-x1 * x2}` ⇒ `y₀ = {ans}`.\nОтвет: **{ans}**."
    )
    return _task("math-8", "math", "ege", "2", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-9 (Текстовые задачи, КИМ 10)
# ---------------------------------------------------------------------------

def _gen_math9(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # Opposite or meeting movement
        v1 = rng.randint(40, 85)
        v2 = rng.randint(45, 90)
        t = rng.randint(2, 6)
        s = (v1 + v2) * t
        ans = t
        statement = (
            f"Из двух городов, расстояние между которыми `{s}` км, одновременно навстречу друг другу "
            f"выехали два автомобиля со скоростями `{v1}` км/ч и `{v2}` км/ч. Через сколько часов они встретятся?"
        )
        hints = [
            "При движении навстречу скорости складываются — это скорость сближения.",
            f"Найди скорость сближения: `{v1} + {v2}` км/ч.",
            f"Раздели расстояние `{s}` км на скорость сближения.",
        ]
        solution = f"Скорость сближения: `{v1} + {v2} = {v1 + v2}` км/ч.\nВремя: `{s} / {v1 + v2} = {ans}` ч.\nОтвет: **{ans}**."
        return _task("math-9", "math", "ege", "10", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        # Joint work with clean integer answer: 1/t1 + 1/t2 = 1/T
        pairs = [(6, 3, 2), (12, 4, 3), (12, 6, 4), (15, 10, 6), (20, 5, 4), (30, 6, 5), (24, 8, 6), (18, 9, 6)]
        t1, t2, ans = rng.choice(pairs)
        scale = rng.choice([1, 2])
        t1, t2, ans = t1 * scale, t2 * scale, ans * scale
        statement = (
            f"Первый книжный сканер оцифровывает архивную папку за `{t1}` мин, а второй — за `{t2}` мин. "
            "За сколько минут они оцифруют эту папку, работая **одновременно**?"
        )
        hints = [
            "При параллельной работе складываются **скорости оцифровки** (доли папки за 1 минуту), а не минуты!",
            f"За 1 минуту сканеры обрабатывают `1/{t1}` и `1/{t2}` папки. Сложи эти дроби.",
            "Найди величину, обратную суммарной скорости — это время совместной работы.",
        ]
        solution = (
            f"Совместная скорость оцифровки: `1/{t1} + 1/{t2} = 1/{ans}` папки в минуту.\n"
            f"Значит, вместе они справятся за **{ans}** мин."
        )
        return _task("math-9", "math", "ege", "10", 2, statement, str(ans), solution, hints)

    # difficulty 3: concentration of mixed solutions OR average speed
    mode = rng.choice(["mix", "avg_speed"])
    if mode == "mix":
        m1 = rng.choice([2, 4, 5, 6, 8])
        m2 = rng.choice([2, 3, 4, 6])
        p1 = rng.choice([10, 15, 20, 25, 30, 40])
        p2 = rng.choice([20, 30, 40, 50, 60])
        while p1 == p2:
            p2 = rng.choice([20, 30, 40, 50, 60])
        # Guarantee exact 1-decimal or integer percentage
        total_m = m1 + m2
        salt = m1 * p1 + m2 * p2
        ans_f = Fraction(salt, total_m)
        if (ans_f.denominator not in (1, 2, 4, 5, 10)):
            m1, m2 = 4, 6
            total_m = 10
            salt = m1 * p1 + m2 * p2
            ans_f = Fraction(salt, total_m)
        ans = _fmt_num(ans_f)
        statement = (
            f"Смешали `{m1}` кг `{p1}%`-го раствора соли и `{m2}` кг `{p2}%`-го раствора. "
            "Сколько **процентов** составляет концентрация соли в получившемся растворе?"
        )
        hints = [
            "Найди массу чистой соли в каждом растворе отдельно (масса · процент / 100).",
            f"Сложи массы соли и раздели на общую массу смеси `{m1} + {m2} = {total_m}` кг.",
            "Умножь долю на `100`, чтобы перевести в проценты.",
        ]
        solution = (
            f"Чистая соль: `{m1}·{p1}% + {m2}·{p2}% = {salt}%·кг`.\n"
            f"Общая масса: `{total_m}` кг. Концентрация: `{salt} / {total_m} = {ans}%`.\nОтвет: **{ans}**."
        )
    else:
        # Harmonic mean pairs for equal distances
        v1, v2 = rng.choice([(60, 40), (60, 30), (90, 60), (75, 50), (30, 20), (80, 20), (120, 40)])
        ans_f = Fraction(2 * v1 * v2, v1 + v2)
        ans = _fmt_num(ans_f)
        statement = (
            f"Первую половину пути автомобиль ехал со скоростью `{v1}` км/ч, "
            f"а вторую половину пути — со скоростью `{v2}` км/ч. "
            "Найдите **среднюю скорость** автомобиля на всём пути (в км/ч)."
        )
        hints = [
            "Средняя скорость — это **не** среднее арифметическое `(v₁ + v₂)/2`!",
            "Используй формулу `v_ср = весь путь / всё время`. Возьми каждую половину за `S`.",
            f"Для равных участков работает короткая формула `2·v₁·v₂ / (v₁ + v₂)`.",
        ]
        solution = (
            f"`v_ср = 2·{v1}·{v2} / ({v1} + {v2}) = {2 * v1 * v2} / {v1 + v2} = {ans}` км/ч.\n"
            f"Ответ: **{ans}**."
        )
    return _task("math-9", "math", "ege", "10", 3, statement, ans, solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-8 (Комбинаторика слов, КИМ 8)
# ---------------------------------------------------------------------------

def _gen_inf8(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        m = rng.choice([3, 4, 5, 6])
        k = rng.choice([3, 4, 5]) if m <= 4 else rng.choice([3, 4])
        ans = m ** k
        alphabet = "АБВГДЕЖ"[:m]
        statement = (
            f"Сколько различных `{k}`-буквенных слов можно составить из букв `{{{', '.join(alphabet)}}}` "
            "(буквы в слове **могут повторяться**)?"
        )
        hints = [
            f"На каждую из `{k}` позиций можно независимо выбрать любую из `{m}` букв.",
            "Правило умножения: перемножь число вариантов для каждой позиции.",
            f"Вычисли `{m}^{k}`.",
        ]
        solution = f"На каждой из `{k}` позиций по `{m}` вариантов: `{m}^{k} = {ans}`.\nОтвет: **{ans}**."
        return _task("inf-8", "inf", "ege", "8", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        mode = rng.choice(["no_repeat", "first_banned"])
        if mode == "no_repeat":
            m = rng.choice([4, 5, 6])
            k = rng.choice([3, 4])
            ans = math.perm(m, k)
            alphabet = "АБВГДЕ"[:m]
            statement = (
                f"Сколько различных `{k}`-буквенных слов можно составить из букв `{{{', '.join(alphabet)}}}`, "
                "если каждая буква используется **не более одного раза**?"
            )
            hints = [
                "На первую позицию можно поставить любую из доступных букв, на вторую — на 1 меньше.",
                f"Вычисли произведение `{k}` убывающих множителей, начиная с `{m}`.",
                "Например, для `m=5, k=3` это `5 · 4 · 3`.",
            ]
            factors = " · ".join(str(m - i) for i in range(k))
            solution = f"Размещения без повторений: `{factors} = {ans}`.\nОтвет: **{ans}**."
        else:
            m = rng.choice([4, 5, 6])
            k = rng.choice([3, 4])
            banned = "А"
            alphabet = "АБВГДЕ"[:m]
            ans = (m - 1) * (m ** (k - 1))
            statement = (
                f"Сколько `{k}`-буквенных слов из алфавита `{{{', '.join(alphabet)}}}` "
                f"(с повторениями) **не начинаются** с буквы `{banned}`?"
            )
            hints = [
                f"На первую позицию можно выбрать любую букву, кроме `{banned}` — это `{m - 1}` варианта(ов).",
                f"На оставшиеся `{k - 1}` позиций ограничений нет — по `{m}` вариантов на каждую.",
                f"Посчитай `({m - 1}) · {m}^{k - 1}`.",
            ]
            solution = f"Первая позиция: `{m - 1}` варианта, остальные `{k - 1}`: по `{m}`. Итого `({m - 1})·{m}^{k - 1} = {ans}`.\nОтвет: **{ans}**."
        return _task("inf-8", "inf", "ege", "8", 2, statement, str(ans), solution, hints)

    # difficulty 3: exact brute-force count — words with EXACTLY 1 vowel
    vowels = rng.choice(["АЕ", "АО"])
    cons_pool = "БВГД"
    n_cons = rng.choice([2, 3])
    cons = cons_pool[:n_cons]
    alphabet = vowels + cons
    k = rng.choice([3, 4])
    ans = sum(1 for w in itertools.product(alphabet, repeat=k) if sum(ch in vowels for ch in w) == 1)
    v_cnt = len(vowels)
    c_cnt = len(cons)
    statement = (
        f"Из букв `{{{', '.join(alphabet)}}}` (гласные: `{vowels}`, согласные: `{cons}`) "
        f"составляют `{k}`-буквенные слова с повторениями. "
        "Сколько слов содержат **ровно одну гласную**?"
    )
    hints = [
        f"Выбери позицию для единственной гласной — для этого есть `{k}` способов.",
        f"На место гласной можно поставить одну из `{v_cnt}` букв, на остальные `{k - 1}` мест — любую из `{c_cnt}` согласных.",
        f"Перемножь: `{k} · {v_cnt} · {c_cnt}^{k - 1}`.",
    ]
    solution = (
        f"Позиций для гласной: `{k}`, гласных: `{v_cnt}`, согласных на оставшихся `{k - 1}` позициях: `{c_cnt}^{k - 1}`.\n"
        f"Итого: `{k} · {v_cnt} · {c_cnt ** (k - 1)} = {ans}`.\nОтвет: **{ans}**."
    )
    return _task("inf-8", "inf", "ege", "8", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-9 (ДЕЛ и побитовая конъюнкция, КИМ 15)
# ---------------------------------------------------------------------------

def _gen_inf9(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # ДЕЛ(x, d1) ∧ ДЕЛ(x, d2) -> ДЕЛ(x, A)  => max A = lcm(d1, d2)
        d1 = rng.choice([4, 6, 8, 9, 10, 12])
        d2 = rng.choice([6, 9, 10, 14, 15, 18])
        while d1 == d2:
            d2 = rng.choice([6, 9, 10, 14, 15, 18])
        ans = math.lcm(d1, d2)
        statement = (
            f"Для какого **наибольшего** натурального `A` формула "
            f"`(ДЕЛ(x, {d1}) ∧ ДЕЛ(x, {d2})) → ДЕЛ(x, A)` тождественно истинна при всех натуральных `x`?"
        )
        hints = [
            "Условие `ДЕЛ(x, d1) ∧ ДЕЛ(x, d2)` означает, что `x` делится на оба числа сразу.",
            f"Наименьшее такое положительное `x` — это `НОК({d1}, {d2})`.",
            "Чтобы любое такое `x` делилось на `A`, `A` должно быть делителем `НОК`, поэтому максимум `A` равен самому `НОК`.",
        ]
        solution = (
            f"`x` делится на `{d1}` и на `{d2}` ⇔ `x` делится на `НОК({d1}, {d2}) = {ans}`.\n"
            f"Максимальное `A = {ans}`.\nОтвет: **{ans}**."
        )
        return _task("inf-9", "inf", "ege", "15", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        # Bitwise AND: (x & m1 != 0) -> ((x & m2 == 0) -> (x & A != 0))
        # Exact solver over 0..1023
        m1 = rng.choice([17, 25, 29, 35, 41, 49, 53])
        m2 = rng.choice([12, 18, 20, 24, 34, 36, 40])
        while m1 == m2 or (m1 & ~m2) == 0:
            m2 = rng.choice([12, 18, 20, 24, 34, 36, 40])
        ans = m1 & ~m2
        # Verify by brute force
        check_ok = all(
            (not (x & m1 != 0)) or (not (x & m2 == 0)) or (x & ans != 0)
            for x in range(1, 256)
        )
        assert check_ok
        statement = (
            f"Обозначим `x & y` побитовую конъюнкцию. Найдите **наименьшее** неотрицательное `A`, при котором формула "
            f"`(x & {m1} ≠ 0) → ((x & {m2} = 0) → (x & A ≠ 0))` истинна для всех натуральных `x`?"
        )
        hints = [
            "Перепиши числа в двоичную систему (как битовые маски).",
            f"Опасные биты — те, которые есть в `{m1}` (`1`), но отсутствуют в `{m2}` (`0`).",
            f"Собери минимальное `A` только из этих битов: `{m1} & (~{m2})`.",
        ]
        solution = (
            f"`{m1} = {bin(m1)[2:]}₂`, `{m2} = {bin(m2)[2:]}₂`.\n"
            f"Биты из `{m1}`, которых нет в `{m2}`: `{bin(ans)[2:]}₂ = {ans}`.\nОтвет: **{ans}**."
        )
        return _task("inf-9", "inf", "ege", "15", 2, statement, str(ans), solution, hints)

    # difficulty 3: ДЕЛ(x, A) -> (ДЕЛ(x, d1) -> ¬ДЕЛ(x, d2)) => smallest A not dividing? No:
    # classic: ¬ДЕЛ(x, A) -> (ДЕЛ(x, d1) -> ¬ДЕЛ(x, d2)) => max A = lcm(d1, d2)
    # Better: (ДЕЛ(x, A) ∧ ДЕЛ(x, d1)) -> ДЕЛ(x, d2) => min A = d2 // gcd(d1, d2)
    d1 = rng.choice([12, 18, 20, 24, 28, 30, 36])
    d2 = rng.choice([15, 16, 21, 27, 32, 35, 45, 48])
    while math.gcd(d1, d2) == d2 or d2 // math.gcd(d1, d2) <= 1:
        d2 = rng.choice([15, 16, 21, 27, 32, 35, 45, 48])
    ans = d2 // math.gcd(d1, d2)
    statement = (
        f"Найдите **наименьшее** натуральное `A`, при котором формула "
        f"`(ДЕЛ(x, A) ∧ ДЕЛ(x, {d1})) → ДЕЛ(x, {d2})` тождественно истинна при всех натуральных `x`."
    )
    hints = [
        f"Чтобы `НОК(A, {d1})` делилось на `{d2}`, `A` должно добавить те простые множители `{d2}`, которых не хватает в `{d1}`.",
        f"Найди `НОД({d1}, {d2})` — это общая часть, которая в `{d1}` уже есть.",
        f"Если взять только недостающие множители в максимальной степени (внимание: для простых степеней!), проверь перебором `A` — и начни с `{d2} / НОД`.",
    ]
    # Exact brute force for smallest natural A such that d2 | lcm(A, d1)
    exact_ans = 1
    while math.lcm(exact_ans, d1) % d2 != 0:
        exact_ans += 1
    ans = exact_ans
    solution = (
        f"Требуется, чтобы `НОК(A, {d1})` делилось на `{d2}`.\n"
        f"Проверяя натуральные `A` (сравнивая разложения на простые множители `{d1}` и `{d2}`), "
        f"находим минимальное `A = {ans}` (проверка: `НОК({ans}, {d1}) = {math.lcm(ans, d1)}`, кратно `{d2}`).\n"
        f"Ответ: **{ans}**."
    )
    return _task("inf-9", "inf", "ege", "15", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-6 (Неравенства и системы, КИМ 13)
# ---------------------------------------------------------------------------

def _gen_ogemath6(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        a = rng.randint(2, 7)
        x0 = rng.randint(-6, 10)
        b = rng.randint(-12, 12)
        rhs = a * x0 + b
        op = rng.choice(["≤", "≥"])
        ans = x0
        ask = "**наибольшее**" if op == "≤" else "**наименьшее**"
        b_str = f" + {b}" if b > 0 else (f" − {abs(b)}" if b < 0 else "")
        statement = f"Решите неравенство `{a}x{b_str} {op} {rhs}`. В ответе укажите {ask} целое решение."
        hints = [
            "Перенеси свободное число в правую часть с противоположным знаком.",
            f"Раздели обе части на положительное число `{a}` — знак неравенства сохраняется.",
            "Так как неравенство нестрогое, граничное целое число входит в ответ!",
        ]
        solution = f"`{a}x {op} {rhs - b}` ⇒ `x {op} {x0}`.\nОтвет: **{ans}**."
        return _task("oge-math-6", "math", "oge", "13", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        # Negative coefficient -> sign flip trap!
        a = rng.randint(-7, -2)
        x0 = rng.randint(-8, 8)
        b = rng.randint(-10, 12)
        rhs = a * x0 + b
        op = rng.choice(["<", ">"])
        flipped = ">" if op == "<" else "<"
        ans = x0 + 1 if flipped == ">" else x0 - 1
        ask = "**наименьшее**" if flipped == ">" else "**наибольшее**"
        b_str = f" + {b}" if b > 0 else (f" − {abs(b)}" if b < 0 else "")
        statement = f"Решите неравенство `{a}x{b_str} {op} {rhs}`. В ответе укажите {ask} целое решение."
        hints = [
            f"Сначала перенеси число вправо: `{a}x {op} {rhs - b}`.",
            f"При делении на **отрицательное** число `{a}` знак неравенства обязательно меняется на `{flipped}`!",
            "Неравенство строгое, поэтому само граничное число в ответ НЕ входит!",
        ]
        solution = (
            f"`{a}x {op} {rhs - b}` ⇒ делим на `{a}` (знак переворачивается!) ⇒ `x {flipped} {x0}`.\n"
            f"Подходящее целое: **{ans}**."
        )
        return _task("oge-math-6", "math", "oge", "13", 2, statement, str(ans), solution, hints)

    # difficulty 3: system of 2 inequalities -> count integers in [lo, hi]
    lo = rng.randint(-5, 4)
    width = rng.randint(3, 8)
    hi = lo + width
    c1 = rng.randint(-4, 6)
    c2 = rng.randint(-6, 4)
    ans = width + 1
    s1 = f"x + {c1} ≥ {lo + c1}" if c1 >= 0 else f"x − {abs(c1)} ≥ {lo + c1}"
    s2 = f"x + {c2} ≤ {hi + c2}" if c2 >= 0 else f"x − {abs(c2)} ≤ {hi + c2}"
    statement = (
        f"Решите систему неравенств: `{s1}` и `{s2}`. "
        "Сколько **целых чисел** входит в множество её решений?"
    )
    hints = [
        "Реши каждое неравенство отдельно, чтобы найти левую и правую границы.",
        f"Получится отрезок `[{lo}; {hi}]` — проверь, включены ли оба конца.",
        "Количество целых чисел в `[a; b]` равно `b − a + 1` (не забудь `+1`!).",
    ]
    solution = f"Из первого: `x ≥ {lo}`. Из второго: `x ≤ {hi}`.\nЦелых чисел в `[{lo}; {hi}]`: `{hi} − ({lo}) + 1 = {ans}`.\nОтвет: **{ans}**."
    return _task("oge-math-6", "math", "oge", "13", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-7 (Графики функций, КИМ 11)
# ---------------------------------------------------------------------------

def _gen_ogemath7(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # Linear function y = kx + b through (0, b) and (x1, y1) -> find k or b
        k = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
        b = rng.randint(-7, 7)
        x1 = rng.randint(1, 5)
        y1 = k * x1 + b
        statement = (
            f"Прямая `y = kx + b` проходит через точки `(0; {b})` и `({x1}; {y1})`. "
            "Найдите угловой коэффициент `k`."
        )
        hints = [
            f"Точка `(0; {b})` сразу задаёт свободный член `b = {b}`.",
            f"Подставь вторую точку `({x1}; {y1})` в `y = kx + ({b})`.",
            f"Вырази `k = ({y1} − ({b})) / {x1}`.",
        ]
        solution = f"`b = {b}`. Тогда `{y1} = k·{x1} + ({b})` ⇒ `k = {k}`.\nОтвет: **{k}**."
        return _task("oge-math-7", "math", "oge", "11", 1, statement, str(k), solution, hints)

    if difficulty == 2:
        # Vertex x0 of parabola y = ax^2 + bx + c
        a = rng.choice([-2, -1, 1, 2, 3])
        x0 = rng.randint(-6, 6)
        b = -2 * a * x0
        c = rng.randint(-8, 8)
        b_part = f" + {b}x" if b > 0 else (f" − {abs(b)}x" if b < 0 else "")
        c_part = f" + {c}" if c > 0 else (f" − {abs(c)}" if c < 0 else "")
        a_part = "x²" if a == 1 else ("−x²" if a == -1 else f"{a}x²")
        statement = f"Найдите абсциссу `x₀` вершины параболы `y = {a_part}{b_part}{c_part}`."
        hints = [
            "Вспомни формулу вершины параболы: `x₀ = −b / (2a)`.",
            f"Выпиши коэффициенты со знаками: `a = {a}`, `b = {b}`.",
            f"Подставь: `x₀ = −({b}) / (2·({a}))`.",
        ]
        solution = f"`x₀ = −({b}) / (2·({a})) = {-b} / {2 * a} = {x0}`.\nОтвет: **{x0}**."
        return _task("oge-math-7", "math", "oge", "11", 2, statement, str(x0), solution, hints)

    # difficulty 3: intersection x or y of two lines
    x_int = rng.randint(-5, 6)
    k1 = rng.choice([-3, -2, -1, 1, 2, 3, 4])
    k2 = rng.choice([-3, -2, -1, 1, 2, 3, 4])
    while k1 == k2:
        k2 = rng.choice([-3, -2, -1, 1, 2, 3, 4])
    y_int = rng.randint(-8, 10)
    b1 = y_int - k1 * x_int
    b2 = y_int - k2 * x_int
    f1 = f"{k1}x + {b1}" if b1 >= 0 else f"{k1}x − {abs(b1)}"
    f2 = f"{k2}x + {b2}" if b2 >= 0 else f"{k2}x − {abs(b2)}"
    ask_y = rng.choice([True, False])
    ans = y_int if ask_y else x_int
    coord = "ординату `y`" if ask_y else "абсциссу `x`"
    statement = f"Найдите {coord} точки пересечения прямых `y = {f1}` и `y = {f2}`."
    hints = [
        "В точке пересечения значения `y` у обеих прямых равны — приравняй правые части!",
        f"Реши линейное уравнение `{f1} = {f2}`, чтобы найти `x`.",
        "Если спрашивают `y`, обязательно подставь найденный `x` в любую из двух формул." if ask_y else "Проверь ответ, подставив `x` в обе формулы.",
    ]
    solution = (
        f"Приравниваем: `{f1} = {f2}` ⇒ `({k1 - k2})x = {b2 - b1}` ⇒ `x = {x_int}`.\n"
        f"Подставим: `y = {k1}·({x_int}) + ({b1}) = {y_int}`.\nОтвет: **{ans}**."
    )
    return _task("oge-math-7", "math", "oge", "11", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-6 (URL и IPv4 адресация, КИМ 7)
# ---------------------------------------------------------------------------

def _gen_ogeinf6(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        proto = rng.choice(["https", "http", "ftp"])
        domain = rng.choice(["ege.ru", "school.org", "info.net", "math.edu"])
        fname = rng.choice(["test.pdf", "task.doc", "index.htm", "data.txt"])
        parts = [f"{proto}://", domain, "/", fname]
        order = [0, 1, 2, 3]
        rng.shuffle(order)
        while order == [0, 1, 2, 3]:
            rng.shuffle(order)
        labels = [f"{i + 1}) `{parts[order[i]]}`" for i in range(4)]
        ans = "".join(str(order.index(k) + 1) for k in range(4))
        statement = (
            f"Доступ к файлу `{fname}`, находящемуся на сервере `{domain}`, осуществляется по протоколу `{proto}`. "
            f"Соберите полный URL из фрагментов: {', '.join(labels)}. Запишите последовательность цифр без пробелов."
        )
        hints = [
            "Схема любого URL: `протокол://сервер/имя_файла`.",
            f"Начни с фрагмента `{proto}://`, затем сразу домен `{domain}`.",
            "После косой черты `/` идёт имя файла.",
        ]
        solution = f"Правильный адрес: `{proto}://{domain}/{fname}`.\nПоследовательность цифр: **{ans}**."
        return _task("oge-inf-6", "inf", "oge", "7", 1, statement, ans, solution, hints)

    if difficulty == 2:
        proto = rng.choice(["https", "http", "ftp"])
        domain = rng.choice(["rus.edu", "demo.ru", "oge.org", "box.net"])
        folder = rng.choice(["2026", "docs", "math", "py"])
        fname = rng.choice(["plan.pdf", "book.txt", "list.doc", "code.py"])
        # 5 parts: proto://, domain, /, folder, /fname
        parts = [f"{proto}://", domain, "/", folder, f"/{fname}"]
        order = [0, 1, 2, 3, 4]
        rng.shuffle(order)
        while order == [0, 1, 2, 3, 4]:
            rng.shuffle(order)
        labels = [f"{i + 1}) `{parts[order[i]]}`" for i in range(5)]
        ans = "".join(str(order.index(k) + 1) for k in range(5))
        statement = (
            f"Файл `{fname}` лежит в каталоге `{folder}` на сервере `{domain}` (протокол `{proto}`). "
            f"Упорядочите фрагменты адреса: {', '.join(labels)}. Ответ запишите строкой из 5 цифр."
        )
        hints = [
            "Структура: `протокол://сервер/каталог/файл`.",
            f"Не перепутай порядок: сначала `{domain}`, потом `/{folder}`, потом `/{fname}`.",
            "Проверь, что между протоколом и сервером стоит `://`, а между каталогом и файлом `/`.",
        ]
        solution = f"Полный URL: `{proto}://{domain}/{folder}/{fname}`.\nОтвет: **{ans}**."
        return _task("oge-inf-6", "inf", "oge", "7", 2, statement, ans, solution, hints)

    # difficulty 3: Count valid IPv4 addresses among 4 candidates (each octet 0..255)
    valid_count = rng.choice([1, 2, 3])
    candidates: list[str] = []
    for i in range(4):
        if i < valid_count:
            octs = [rng.randint(1, 254), rng.randint(0, 255), rng.randint(0, 255), rng.randint(1, 254)]
        else:
            bad_pos = rng.randint(0, 3)
            octs = [rng.randint(1, 254), rng.randint(0, 255), rng.randint(0, 255), rng.randint(1, 254)]
            octs[bad_pos] = rng.randint(256, 399)
        candidates.append(".".join(str(x) for x in octs))
    rng.shuffle(candidates)
    ans = str(valid_count)
    c_str = ", ".join(f"`{c}`" for c in candidates)
    statement = (
        f"Сколько из приведённых записей являются **корректными IPv4-адресами**: {c_str}?"
    )
    hints = [
        "IPv4-адрес состоит из 4 десятичных чисел, разделённых точками.",
        "Каждое число (октет) должно лежать строго в диапазоне от `0` до `255` включительно.",
        "Проверь каждый адрес на числа `≥ 256`.",
    ]
    solution = f"Проверяя, что все 4 октета в каждом адресе ≤ `255`, находим корректных адресов: **{ans}**."
    return _task("oge-inf-6", "inf", "oge", "7", 3, statement, ans, solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-7 (Поисковые запросы, КИМ 8)
# ---------------------------------------------------------------------------

def _gen_ogeinf7(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        a = rng.randint(120, 450)
        b = rng.randint(120, 450)
        inter = rng.randint(30, min(a, b) - 20)
        union = a + b - inter
        statement = (
            f"По запросу `А` найдено `{a}` тыс. страниц, по запросу `Б` — `{b}` тыс., "
            f"по запросу `А & Б` — `{inter}` тыс. Сколько тыс. страниц найдётся по запросу `А | Б`?"
        )
        hints = [
            "Применяй формулу включений-исключений (круги Эйлера): `|A | B| = |A| + |B| − |A & B|`.",
            "Почему вычитаем пересечение? Потому что общие страницы посчитались дважды!",
            f"Вычисли `{a} + {b} − {inter}`.",
        ]
        solution = f"`|А | Б| = {a} + {b} − {inter} = {union}` тыс.\nОтвет: **{union}**."
        return _task("oge-inf-7", "inf", "oge", "8", 1, statement, str(union), solution, hints)

    if difficulty == 2:
        a = rng.randint(150, 500)
        b = rng.randint(150, 500)
        inter = rng.randint(40, min(a, b) - 25)
        union = a + b - inter
        statement = (
            f"По запросу `А` найдено `{a}` тыс. страниц, по запросу `Б` — `{b}` тыс., "
            f"по запросу `А | Б` — `{union}` тыс. Сколько тыс. страниц найдётся по запросу `А & Б`?"
        )
        hints = [
            "Вырази пересечение из формулы: `|A & B| = |A| + |B| − |A | B|`.",
            f"Сначала сложи `{a} + {b}`.",
            f"Вычти объединение `{union}`.",
        ]
        solution = f"`|А & Б| = {a} + {b} − {union} = {inter}` тыс.\nОтвет: **{inter}**."
        return _task("oge-inf-7", "inf", "oge", "8", 2, statement, str(inter), solution, hints)

    # difficulty 3: 3 sets where A and C do not intersect (|A & C| = 0)
    a = rng.randint(140, 320)
    b = rng.randint(180, 380)
    c = rng.randint(140, 320)
    ab = rng.randint(30, 90)
    bc = rng.randint(30, 90)
    # |A | B | C| = |A| + |B| + |C| - |A&B| - |B&C| (since |A&C|=0 and |A&B&C|=0)
    total = a + b + c - ab - bc
    statement = (
        f"Для трёх запросов `А`, `Б`, `В` известно, что `А & В = 0`. "
        f"Дано: `А = {a}`, `Б = {b}`, `В = {c}`, `А & Б = {ab}`, `Б & В = {bc}` (тыс. страниц). "
        "Сколько тыс. страниц найдётся по запросу `А | Б | В`?"
    )
    hints = [
        "Раз `А & В = 0`, круги `А` и `В` не пересекаются — тройного пересечения `А & Б & В` тоже нет!",
        "Формула упрощается: `|A | Б | В| = |А| + |Б| + |В| − |А & Б| − |Б & В|`.",
        f"Сложи `{a} + {b} + {c}` и вычти `{ab} + {bc}`.",
    ]
    solution = f"`{a} + {b} + {c} − {ab} − {bc} = {total}` тыс.\nОтвет: **{total}**."
    return _task("oge-inf-7", "inf", "oge", "8", 3, statement, str(total), solution, hints)


KIM32_GENERATORS: dict[str, Callable[[int, random.Random], dict[str, Any]]] = {
    "math-8": _gen_math8,
    "math-9": _gen_math9,
    "inf-8": _gen_inf8,
    "inf-9": _gen_inf9,
    "oge-math-6": _gen_ogemath6,
    "oge-math-7": _gen_ogemath7,
    "oge-inf-6": _gen_ogeinf6,
    "oge-inf-7": _gen_ogeinf7,
}
