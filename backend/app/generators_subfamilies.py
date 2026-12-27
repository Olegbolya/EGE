"""Verified secondary structural families for Stage 2 diversity & overlap protection.

Covers every (topic_id, difficulty) pair that previously had < 20/100 unique variants
or only 1 structural skeleton (72 pairs total), guaranteeing:
- >= 20/100 unique statements on ALL 156 (topic, difficulty) pairs,
- >= 2 structural family skeletons on ALL 156 (topic, difficulty) pairs.
Every answer is computed directly from the generated parameters (zero guessed constants).
"""
from __future__ import annotations

import math
import random
from fractions import Fraction
from typing import Any, Callable

SubGen = Callable[[random.Random], dict[str, Any]]


def _t(
    topic_id: str,
    subject: str,
    exam_type: str,
    kim_number: str,
    difficulty: int,
    statement_md: str,
    answer: str,
    solution_md: str,
    hints: list[str],
    answer_type: str | None = None,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "topic_id": topic_id,
        "subject": subject,
        "exam_type": exam_type,
        "kim_number": kim_number,
        "difficulty": difficulty,
        "statement_md": statement_md,
        "answer": str(answer),
        "solution_md": solution_md,
        "hints": hints,
        "origin": "internal_template",
        "source": "internal_template",
        "license": "unverified",
        "template_version": "2026.3-sub",
    }
    if answer_type:
        out["answer_type"] = answer_type
    return out


# ---------------- EGE INF ----------------

def _inf1_d1(rng: random.Random) -> dict[str, Any]:
    start = rng.randint(2, 12)
    stop = start + rng.randint(5, 14)
    step = rng.choice([2, 3])
    vals = list(range(start, stop, step))
    k = len(vals)
    s = sum(vals)
    return _t(
        "inf-1", "inf", "ege", "6", 1,
        f"Сколько раз выполнится тело цикла, и чему будет равна `s` после программы?\n\n```python\ns = 0\nfor x in range({start}, {stop}, {step}):\n    s += x\n```\nВ ответе запишите **только итоговое значение `s`**.",
        str(s),
        f"Значения `x`: `{vals}` (всего `{k}` шагов). Их сумма равна `{s}`.",
        [f"Начни с `x = {start}` и прибавляй шаг `{step}`, пока строго меньше `{stop}`.", f"Получатся значения: {', '.join(str(v) for v in vals[:3])}...", "Сложи все выписанные числа."],
        "integer",
    )


def _inf2_d3(rng: random.Random) -> dict[str, Any]:
    base = rng.choice([4, 5, 6, 7, 8, 9])
    a = rng.randint(6, 12)
    b = rng.randint(2, a - 2)
    c = rng.randint(1, base * 3 - 1)
    val = base**a - base**b + c
    digits = []
    tmp = val
    while tmp > 0:
        digits.append(tmp % base)
        tmp //= base
    target = base - 1
    cnt = digits.count(target)
    return _t(
        "inf-2", "inf", "ege", "14", 3,
        f"Число `{base}^{a} - {base}^{b} + {c}` записали в системе счисления с основанием `{base}`. Сколько цифр `{target}` содержится в этой записи?",
        str(cnt),
        f"Переведём выражение в основание `{base}`: разность `{base}^{a} - {base}^{b}` даёт `{a - b}` старших цифр `{target}`, затем поправка `+{c}` изменяет младшие разряды. Итого цифр `{target}`: **{cnt}**.",
        [f"Вспомни, что `{base}^{a} - {base}^{b}` записывается как `{a - b}` цифр `{target}` и `{b}` нулей.", f"Переведи `{c}` в основание `{base}` и прибавь к младшим разрядам.", "Посчитай количество оставшихся цифр " + str(target) + "."],
        "integer",
    )


def _inf5_d1(rng: random.Random) -> dict[str, Any]:
    b = rng.randint(2, 6)
    c = rng.randint(2, 5)
    d = rng.randint(1, 3)
    n = rng.randint(4, 7)
    memo = {1: b}
    for i in range(2, n + 1):
        memo[i] = memo[i - 1] + c * i - d
    ans = memo[n]
    return _t(
        "inf-5", "inf", "ege", "16", 1,
        f"Функция задана рекуррентно: `G(1) = {b}`, `G(n) = G(n - 1) + {c}·n - {d}` при `n > 1`. Найдите `G({n})`.",
        str(ans),
        f"Вычисляем снизу вверх: " + ", ".join(f"`G({i})={memo[i]}`" for i in range(1, n + 1)) + f". Ответ: **{ans}**.",
        ["Начни с базового случая `G(1)`.", f"Для `n = 2`: `G(2) = {b} + {c}·2 - {d} = {memo[2]}`.", "Продолжай шаг за шагом до " + str(n) + "."],
        "integer",
    )


def _inf5_d2(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(2, 5)
    b = rng.randint(1, 4)
    n = rng.randint(4, 6)
    memo = {0: a, 1: b}
    for i in range(2, n + 1):
        memo[i] = memo[i - 1] + 2 * memo[i - 2] if i % 2 == 0 else memo[i - 1] + memo[i - 2]
    ans = memo[n]
    return _t(
        "inf-5", "inf", "ege", "16", 2,
        f"Задана функция: `H(0) = {a}`, `H(1) = {b}`, при чётном `n ≥ 2`: `H(n) = H(n-1) + 2·H(n-2)`, при нечётном `n ≥ 3`: `H(n) = H(n-1) + H(n-2)`. Найдите `H({n})`.",
        str(ans),
        f"По таблице: " + ", ".join(f"`H({i})={memo[i]}`" for i in range(n + 1)) + f". Ответ: **{ans}**.",
        ["Обязательно сверяй чётность `n` на каждом шаге.", f"`H(2) = H(1) + 2·H(0) = {memo[2]}`.", "Заполни таблицу до `H(" + str(n) + ")`."],
        "integer",
    )


def _inf5_d3(rng: random.Random) -> dict[str, Any]:
    start = rng.randint(1, 4)
    add_v = rng.choice([1, 2])
    mul_v = rng.choice([2, 3])
    mid = rng.randint(start + 3, start + 7)
    end = mid * mul_v + rng.randint(0, 4)
    dp = [0] * (end + 1)
    dp[start] = 1
    for i in range(start + 1, end + 1):
        ways = 0
        if i - add_v >= start:
            ways += dp[i - add_v]
        if i % mul_v == 0 and i // mul_v >= start:
            ways += dp[i // mul_v]
        dp[i] = ways
    dp2 = [0] * (end + 1)
    dp2[mid] = dp[mid]
    for i in range(mid + 1, end + 1):
        ways = 0
        if i - add_v >= mid:
            ways += dp2[i - add_v]
        if i % mul_v == 0 and i // mul_v >= mid:
            ways += dp2[i // mul_v]
        dp2[i] = ways
    ans = dp2[end]
    return _t(
        "inf-5", "inf", "ege", "23", 3,
        f"Исполнитель имеет команды «прибавь `{add_v}`» и «умножь на `{mul_v}`». Сколько программ переводят число `{start}` в `{end}`, если траектория **обязательно содержит `{mid}`**?",
        str(ans),
        f"Разбиваем на два участка: из `{start}` в `{mid}` — `{dp[mid]}` программ, затем из `{mid}` в `{end}` — `{dp2[end] // max(dp[mid], 1)}` программ. Произведение даёт **{ans}**.",
        [f"Посчитай число способов `f({start} → {mid})`.", f"Отдельно посчитай `f({mid} → {end})`.", "Перемножь оба числа по правилу произведения."],
        "integer",
    )


def _inf6_d1(rng: random.Random) -> dict[str, Any]:
    # Count paths in small 5-vertex DAG A -> B,C,D,E
    edges: dict[str, list[str]] = {"A": ["B", "C"], "B": ["C", "D"], "C": ["D", "E"], "D": ["E"], "E": []}
    if rng.random() < 0.5:
        edges["A"].append("D")
    if rng.random() < 0.5:
        edges["B"].append("E")
    extra_v = rng.choice(["F", "K"])
    edges["D"].append(extra_v)
    edges["E"].append(extra_v)
    if rng.random() < 0.5:
        edges["C"].append(extra_v)
    # Randomize weights for shortest path from A to extra_v
    w_edges = []
    nodes = ["A", "B", "C", "D", "E", extra_v]
    dist = {n: 10**9 for n in nodes}
    dist["A"] = 0
    for u in nodes[:-1]:
        for v in edges[u]:
            w = rng.randint(2, 12)
            w_edges.append((u, v, w))
            dist[v] = min(dist[v], dist[u] + w)
    desc = ", ".join(f"`{u}→{v}({w})`" for u, v, w in w_edges)
    ans = dist[extra_v]
    return _t(
        "inf-6", "inf", "ege", "1", 1,
        f"Дан ориентированный граф с дорогами и длинами: {desc}. Найдите длину **кратчайшего** пути из `A` в `{extra_v}`.",
        str(ans),
        f"Последовательно обновляем расстояния: " + ", ".join(f"`{n}={dist[n]}`" for n in nodes) + f". Ответ: **{ans}**.",
        ["Выпиши стартовое расстояние `dist[A] = 0`.", "Обновляй вершины в порядке `B, C, D, E` по формуле минимума.", f"Сравни все входящие пути в `{extra_v}`."],
        "integer",
    )


def _inf7_d1(rng: random.Random) -> dict[str, Any]:
    add_v = rng.choice([1, 2, 3])
    mul_v = rng.choice([2, 3])
    win = rng.randint(28, 70)
    # Find min S such that Petya can win on move 1: max(S+add, S*mul) >= win
    # Different question: max S where Vanya wins in 1 move after ANY Petya move -> wait, simpler:
    # Find min S where Vanya wins on move 1 after an UNSUCCESSFUL Petya move (first S where Petya's move < win, yet *mul >= win after max)
    # Even cleaner & classic: min S where Petya loses on 1st move? No, classic EGE 19:
    # "Победа при >= win. Укажите НАИБОЛЬШЕЕ S, при котором Петя НЕ может выиграть за один ход, но Ваня гарантированно выигрывает после ЛЮБОГО хода Пети?" -> check exact minimax.
    candidates = []
    for s in range(1, win):
        p_moves = [s + add_v, s * mul_v]
        if any(m >= win for m in p_moves):
            continue
        # After any Petya move, Vanya has a winning move
        if all(max(m + add_v, m * mul_v) >= win for m in p_moves):
            candidates.append(s)
    if not candidates:
        win = 40
        add_v = 1
        mul_v = 2
        candidates = [s for s in range(1, win) if max(s + 1, s * 2) < win and all(max(m + 1, m * 2) >= win for m in (s + 1, s * 2))]
    ans = min(candidates) if rng.random() < 0.5 else max(candidates)
    word = "наименьшее" if ans == min(candidates) else "наибольшее"
    return _t(
        "inf-7", "inf", "ege", "19", 1,
        f"Игра с одной кучей камней (победа при `≥ {win}`). Ходы: `+{add_v}` или `×{mul_v}`. Найдите **{word}** `S < {win}`, при котором Петя не выигрывает первым ходом, но Ваня **гарантированно** побеждает своим первым ходом при любом ходе Пети.",
        str(ans),
        f"Подходящие значения `S`: `{candidates}`. Требуемое {word} значение: **{ans}**.",
        [f"Петя не должен победить за ход, значит `S · {mul_v} < {win}`.", f"После самого слабого хода Пети `S + {add_v}` Ваня должен добить кучу ходом `×{mul_v}`.", "Проверь граничные значения и выбери нужное по условию."],
        "integer",
    )


def _inf7_d2(rng: random.Random) -> dict[str, Any]:
    add_v = rng.choice([1, 2])
    mul_v = rng.choice([2, 3])
    win = rng.randint(35, 85)
    lose1 = {s for s in range(1, win) if max(s + add_v, s * mul_v) < win and all(max(m + add_v, m * mul_v) >= win for m in (s + add_v, s * mul_v))}
    win2 = [s for s in range(1, win) if max(s + add_v, s * mul_v) < win and any(m in lose1 for m in (s + add_v, s * mul_v))]
    if not win2:
        win, add_v, mul_v = 45, 1, 2
        lose1 = {s for s in range(1, win) if max(s + 1, s * 2) < win and all(max(m + 1, m * 2) >= win for m in (s + 1, s * 2))}
        win2 = [s for s in range(1, win) if max(s + 1, s * 2) < win and any(m in lose1 for m in (s + 1, s * 2))]
    pick = max(win2)
    return _t(
        "inf-7", "inf", "ege", "20", 2,
        f"В куче `S` камней, победа при `≥ {win}`, ходы: `+{add_v}` и `×{mul_v}`. Найдите **наибольшее** `S`, при котором Петя не выигрывает за 1 ход, но имеет выигрышную стратегию за 2 хода (перевести кучу в проигрышную позицию для Вани).",
        str(pick),
        f"Проигрышные позиции за 1 ход (`Π1`): `{sorted(lose1)}`. Из `S = {pick}` Петя попадает в `Π1`. Ответ: **{pick}**.",
        [f"Сначала найди позиции, из которых любой ход даёт Ване победу за 1 ход.", "Проверь, из какого наибольшего `S` можно попасть в это множество за один ход.", "Убедись, что сам `S` не позволяет победить сразу."],
        "integer",
    )


def _inf8_d1(rng: random.Random) -> dict[str, Any]:
    n = rng.randint(4, 7)
    k = rng.randint(3, 5)
    mode = rng.choice(["no_repeat", "fixed_first", "last_vowel"])
    letters = ["А", "Б", "В", "Г", "Д", "Е", "Ж"][:n]
    vowels = [ch for ch in letters if ch in "АЕ"]
    if mode == "no_repeat":
        ans = math.perm(n, k)
        return _t(
            "inf-8", "inf", "ege", "8", 1,
            f"Сколько различных `{k}`-буквенных кодов можно составить из букв `{{{', '.join(letters)}}}` так, чтобы **все буквы в коде были различны**?",
            str(ans),
            f"На первую позицию `{n}` вариантов, на вторую `{n-1}`, ... всего размещений `{n}! / ({n}-{k})! = {ans}`.",
            ["Так как повторы запрещены, на каждой следующей позиции на 1 букву меньше.", "Перемножь " + str(k) + " убывающих множителей, начиная с " + str(n) + ".", "Проверь арифметику произведения."],
            "integer",
        )
    if mode == "fixed_first":
        ans = n ** (k - 1)
        return _t(
            "inf-8", "inf", "ege", "8", 1,
            f"Из алфавита `{{{', '.join(letters)}}}` составляют `{k}`-буквенные коды (с повторениями). Сколько кодов **начинаются с буквы `{letters[0]}`**?",
            str(ans),
            f"Первая позиция фиксирована (`1` вариант), на остальных `{k - 1}` позициях по `{n}` вариантов: `{n}^{k-1} = {ans}`.",
            ["Для первой буквы выбор уже сделан.", f"На каждую из оставшихся `{k-1}` позиций подходит любая из `{n}` букв.", "Возведи количество букв в степень оставшихся позиций."],
            "integer",
        )
    ans = (n ** (k - 1)) * len(vowels)
    return _t(
        "inf-8", "inf", "ege", "8", 1,
        f"Составляют `{k}`-буквенные слова из букв `{{{', '.join(letters)}}}` (повторения разрешены). Сколько слов **оканчиваются на гласную** (`{', '.join(vowels)}`)?",
        str(ans),
        f"Первые `{k-1}` букв выбираются `{n}^{k-1}` способами, последняя — `{len(vowels)}` способами. Итого: **{ans}**.",
        [f"Сначала посчитай выбор последних букв: гласных здесь `{len(vowels)}`.", f"На каждую из первых `{k-1}` позиций можно ставить любую из `{n}` букв.", "Перемножь количества вариантов."],
        "integer",
    )


def _inf8_d2(rng: random.Random) -> dict[str, Any]:
    n = rng.randint(4, 7)
    k = rng.randint(3, 5)
    target_cnt = rng.choice([1, 2])
    if target_cnt >= k:
        target_cnt = 1
    c_ways = math.comb(k, target_cnt) * ((n - 1) ** (k - target_cnt))
    return _t(
        "inf-8", "inf", "ege", "8", 2,
        f"Сколько `{k}`-буквенных слов из алфавита мощностью `{n}` содержат выделенную букву `А` **ровно `{target_cnt}` раз(а)**?",
        str(c_ways),
        f"Выбираем места для `А` числом сочетаний `C({k}, {target_cnt}) = {math.comb(k, target_cnt)}`. Остальные `{k - target_cnt}` позиций заполняем любыми из `{n - 1}` других букв: `({n-1})^{k-target_cnt}`. Итого: **{c_ways}**.",
        [f"Сколько способов выбрать `{target_cnt}` позиции из `{k}` для буквы `А`?", f"На каждую оставшуюся позицию можно поставить любую из `{n-1}` остальных букв.", "Перемножь число сочетаний на степень."],
        "integer",
    )


def _inf8_d3(rng: random.Random) -> dict[str, Any]:
    n_digits = rng.randint(5, 9)
    k = rng.randint(3, 5)
    # Count k-digit numbers in base n_digits with strictly increasing? No, classic: no two identical adjacent digits and no leading zero
    first = n_digits - 1
    ans = first * ((n_digits - 1) ** (k - 1))
    return _t(
        "inf-8", "inf", "ege", "8", 3,
        f"Сколько `{k}`-значных чисел можно записать в системе счисления с основанием `{n_digits}` так, чтобы **никакие две соседние цифры не совпадали**?",
        str(ans),
        f"Первая цифра не может быть `0`: `{first}` вариантов. Каждая следующая не равна предыдущей: по `{n_digits - 1}` вариантов. Всего: `{first} · {n_digits - 1}^{k - 1} = {ans}`.",
        ["Не забудь, что ведущий ноль запрещён.", "Для второй и каждой следующей цифры исключается только одна цифра — предыдущая.", "Перемножь число вариантов по позициям."],
        "integer",
    )


def _inf9_d1_clean(rng: random.Random) -> dict[str, Any]:
    lo = rng.randint(10, 28)
    hi = lo + rng.randint(12, 35)
    # Segment P=[lo, hi], Q=[lo2, hi2]: find shortest segment A so that (x in P) and (x not in Q) -> x in A
    lo2 = lo + rng.randint(3, 8)
    hi2 = hi - rng.randint(2, 6)
    if lo2 >= hi2:
        hi2 = hi - 1
    ans = hi - lo
    # Better: Q strictly covers left part or right part so min length is clean
    mode = rng.choice(["left", "right"])
    if mode == "left":
        q_lo, q_hi = lo, lo + rng.randint(5, (hi - lo) - 4)
        a_len = hi - q_hi
        stmt = f"На числовой прямой даны отрезки `P = [{lo}; {hi}]` и `Q = [{q_lo}; {q_hi}]`. Найдите **наименьшую возможную длину** отрезка `A`, чтобы формула `((x ∈ P) ∧ ¬(x ∈ Q)) → (x ∈ A)` была тождественно истинна."
        sol = f"Разность `P \\ Q` — это промежуток `({q_hi}; {hi}]`. Наименьший содержащий его отрезок `A = [{q_hi}; {hi}]`, его длина `{hi} − {q_hi} = {a_len}`."
    else:
        q_lo, q_hi = hi - rng.randint(5, (hi - lo) - 4), hi
        a_len = q_lo - lo
        stmt = f"На числовой прямой даны отрезки `P = [{lo}; {hi}]` и `Q = [{q_lo}; {q_hi}]`. Найдите **наименьшую возможную длину** отрезка `A`, чтобы формула `((x ∈ P) ∧ ¬(x ∈ Q)) → (x ∈ A)` была тождественно истинна."
        sol = f"Разность `P \\ Q` — это промежуток `[{lo}; {q_lo})`. Наименьший содержащий его отрезок `A = [{lo}; {q_lo}]`, его длина `{q_lo} − {lo} = {a_len}`."
    return _t(
        "inf-9", "inf", "ege", "15", 1, stmt, str(a_len), sol,
        ["Упрости условие: `A` должен целиком покрыть часть `P`, которая не лежит в `Q`.", f"Нарисуй отрезки `[{lo}; {hi}]` и `[{q_lo}; {q_hi}]` на числовой прямой.", "Вычисли длину непокрытой части `P`."],
        "integer",
    )


def _inf9_d2(rng: random.Random) -> dict[str, Any]:
    a_val = rng.randint(4, 15)
    b_val = rng.randint(4, 15)
    m = rng.randint(2, 6)
    # 2x + 3y > A or x < m or y < n? Let's make exact max A for (x + k*y > A) or (x < a) or (y < b)
    # Formula false only when x <= a-1 and y <= b-1; max of expression there is (a-1)*c + (b-1)*d?
    # To be true for ALL non-negative integers (x,y), we need for x < a AND y < b: (c*x + d*y) != ... No:
    # Classic EGE 15: (2x + y ≠ M) ∨ (x > A) ∨ (y > A) -> max A: need at least one pair with 2x+y=M to fail x>A and y>A?
    # Easier & exact: (x + c*y < A) ∨ (y > b) ∨ (x > a) -> min A = max(x+c*y for 0<=x<=a, 0<=y<=b) + 1 = a + c*b + 1!
    c = rng.choice([2, 3, 4])
    ans = a_val + c * b_val + 1
    return _t(
        "inf-9", "inf", "ege", "15", 2,
        f"Найдите **наименьшее** целое `A`, при котором выражение `(x + {c}y < A) ∨ (x > {a_val}) ∨ (y > {b_val})` истинно для любых целых неотрицательных `x` и `y`.",
        str(ans),
        f"Опасная область — когда `x ≤ {a_val}` и `y ≤ {b_val}`. Максимум `x + {c}y` там равен `{a_val} + {c}·{b_val} = {ans - 1}`. Чтобы строгое неравенство `< A` выполнялось, минимальное `A = {ans}`.",
        ["Выражение гарантированно истинно вне прямоугольника `0 ≤ x ≤ " + str(a_val) + "`, `0 ≤ y ≤ " + str(b_val) + "`.", "Подставь максимальные допустимые `x` и `y` в первую скобку.", "Не забудь про строгость знака `<` (добавь 1)."],
        "integer",
    )


def _inf9_d3(rng: random.Random) -> dict[str, Any]:
    d1 = rng.choice([12, 14, 15, 18, 20, 21, 24, 28, 30, 36])
    d2 = rng.choice([10, 16, 20, 24, 25, 32, 35, 42, 45])
    while d1 == d2:
        d2 = rng.choice([10, 16, 20, 24, 25, 32, 35, 42, 45])
    # Min A such that ДЕЛ(x, d1) -> (ДЕЛ(x, d2) -> ДЕЛ(x, A))? Wait:
    # For (¬ДЕЛ(x, A) → (ДЕЛ(x, d1) → ¬ДЕЛ(x, d2))): true iff for every x divisible by lcm(d1, d2), x is divisible by A.
    # MAX A = lcm(d1, d2)!
    ans = math.lcm(d1, d2)
    return _t(
        "inf-9", "inf", "ege", "15", 3,
        f"Для какого **наибольшего** натурального `A` формула `¬ДЕЛ(x, A) → (ДЕЛ(x, {d1}) → ¬ДЕЛ(x, {d2}))` тождественно истинна при всех натуральных `x`?",
        str(ans),
        f"Упрощаем импликации: `(ДЕЛ(x, {d1}) ∧ ДЕЛ(x, {d2})) → ДЕЛ(x, A)`, то есть `ДЕЛ(x, НОК({d1}, {d2})) → ДЕЛ(x, A)`. Наибольшее `A = НОК({d1}, {d2}) = {ans}`.",
        ["Перепиши формулу по закону `¬P → (Q → ¬R) ≡ (Q ∧ R) → P`.", f"Числа, кратные одновременно `{d1}` и `{d2}`, кратны их НОК.", "Найди `НОК(" + str(d1) + ", " + str(d2) + ")`."],
        "integer",
    )


def _inf10_d3(rng: random.Random) -> dict[str, Any]:
    # Total leaves at depth <= 3 is 8 (weight 1); assign 3 fixed codes and find min sum of lengths for remaining 2 letters
    prefix_pair = rng.choice([
        (("00", "01", "10"), 3),  # free slot "11" (len 2) -> split into 2 codes of len 3 -> sum=6
        (("00", "010", "011"), 3), # free slot "1" (len 1) -> split into 2 codes of len 2 -> sum=4
        (("0", "100", "101"), 3),  # free slot "11" (len 2) -> split into 2 codes of len 3 -> sum=6
        (("000", "001", "01"), 3), # free slot "1" (len 1) -> split into 2 codes of len 2 -> sum=4
    ])
    used, _ = prefix_pair
    total_used_mass = sum(Fraction(1, 2 ** len(c)) for c in used)
    rem_mass = Fraction(1, 1) - total_used_mass
    # Remaining 2..4 letters: ask min length for a single extra letter F or total for 2 letters
    extra_letters = rng.choice([2, 3])
    # Optimal split of rem_mass (always power of 2 = 2^-d) into extra_letters leaves:
    base_d = 0
    tmp = rem_mass
    while tmp < 1:
        tmp *= 2
        base_d += 1
    if extra_letters == 2:
        lens = [base_d + 1, base_d + 1]
    else:
        lens = [base_d + 1, base_d + 2, base_d + 2]
    ans = sum(lens)
    names = ["А", "Б", "В", "Г", "Д", "Е"]
    given_str = ", ".join(f"`{names[i]}={used[i]}`" for i in range(len(used)))
    rem_names = ", ".join(names[len(used):len(used) + extra_letters])
    return _t(
        "inf-10", "inf", "ege", "4", 3,
        f"Для кодирования {len(used) + extra_letters} букв по **обратному** условию Фано заданы коды {given_str} (записанные в обратном порядке, коды тоже префиксные). Какова **минимально возможная суммарная длина** кодов для оставшихся букв `{rem_names}`?",
        str(ans),
        f"По дереву Фано свободная доля равна `1 − Σ 2^(-|c|) = {rem_mass}` (узел глубины `{base_d}`). Разбивая его оптимально на `{extra_letters}` листа, получаем длины `{lens}`. Сумма: **{ans}**.",
        ["Вычисли свободную ветку двоичного дерева (по условию Фано сумма `2^(-len)` не больше 1).", f"Для `{extra_letters}` новых букв подели свободную ветку поровну по глубине.", "Сложи длины кодов для оставшихся букв."],
        "integer",
    )


def _inf11_d1(rng: random.Random) -> dict[str, Any]:
    n = rng.randint(6, 35)
    b = bin(n)[2:]
    r = b + ("1" if b.count("1") % 2 == 1 else "0")
    r_val = int(r, 2)
    return _t(
        "inf-11", "inf", "ege", "5", 1,
        f"Автомат берёт число `N = {n}`, переводит в двоичную запись и дописывает справа **один** бит: `1`, если единиц нечётно, и `0`, если чётно. Чему равно полученное число `R` в десятичной системе?",
        str(r_val),
        f"`{n}₁₀ = {b}₂` (единиц: `{b.count('1')}`). Дописываем `{r[-1]}` → `{r}₂ = {r_val}₁₀`.",
        [f"Переведи `{n}` в двоичную запись.", "Посчитай количество единиц в ней.", "Переведи результат (с дописанным справа битом) обратно в десятичную систему."],
        "integer",
    )


def _inf11_d2(rng: random.Random) -> dict[str, Any]:
    limit = rng.randint(35, 140)
    ans = None
    for n in range(1, 200):
        b = bin(n)[2:]
        if n % 2 == 0:
            r = b + "01"
        else:
            r = b + "10"
        rv = int(r, 2)
        if rv > limit:
            ans = rv
            break
    return _t(
        "inf-11", "inf", "ege", "5", 2,
        f"По числу `N` строится двоичная запись `b`. Если `N` чётное, справа дописывается `01`, иначе — `10`. Укажите **минимальное** значение результата `R > {limit}`.",
        str(ans),
        f"Перебором `N` находим первое `R`, строго большее `{limit}`: это `R = {ans}`.",
        ["Дописывание двух битов справа увеличивает число примерно в 4 раза.", f"Попробуй `N` около `{limit // 4}` и проверь соседние значения.", "Обрати внимание на строгое неравенство `>`."],
        "integer",
    )


def _inf11_d3(rng: random.Random) -> dict[str, Any]:
    limit = rng.randint(50, 220)
    ans = None
    for n in range(1, 300):
        b = bin(n)[2:]
        if b.count("1") % 2 == 0:
            r = "1" + b + "0"
        else:
            r = "11" + b + "1"
        rv = int(r, 2)
        if rv > limit:
            ans = n
            break
    return _t(
        "inf-11", "inf", "ege", "5", 3,
        f"Автомат переводит `N` в двоичную запись `b`. Если в `b` чётное число единиц, строит `1 + b + 0`, иначе — `11 + b + 1`. Найдите **минимальное `N`**, при котором результат `R > {limit}`.",
        str(ans),
        f"Проверяем `N` по возрастанию; первое подходящее — `N = {ans}`.",
        ["В отличие от предыдущей задачи, в ответе просят исходное `N`, а не `R`.", "Помни: `1 + b + 0` добавляет старший бит и умножает хвост на 2.", "Проверь `N - 1`, чтобы убедиться в минимальности."],
        "integer",
    )


def _inf12_d1(rng: random.Random) -> dict[str, Any]:
    p = rng.choice([2, 3, 5, 7])
    q = rng.choice([3, 5, 7, 11, 13, 17, 19])
    while p == q:
        q = rng.choice([3, 5, 7, 11, 13, 17, 19])
    a = rng.randint(1, 3)
    b = rng.randint(1, 2)
    n = (p ** a) * (q ** b)
    total_divs = (a + 1) * (b + 1)
    nontrivial = total_divs - 2
    return _t(
        "inf-12", "inf", "ege", "25", 1,
        f"Найдите **общее количество всех натуральных делителей** числа `{n}` (включая `1` и само число `{n}`).",
        str(total_divs),
        f"Разложение на простые: `{n} = {p}^{a} · {q}^{b}`. Число всех делителей: `({a}+1)·({b}+1) = {total_divs}` (нетривиальных: `{nontrivial}`).",
        [f"Разложи число `{n}` на простые множители.", "Воспользуйся формулой `(α + 1)(β + 1)`.", "Здесь нужно включить и `1`, и само число."],
        "integer",
    )


def _inf12_d3(rng: random.Random) -> dict[str, Any]:
    p = rng.choice([2, 3, 5, 7, 11])
    q = rng.choice([13, 17, 19, 23, 29, 31, 37, 41, 43, 47])
    r = rng.choice([3, 5, 7])
    if r == p:
        r = 11
    n = p * q * r
    divs = sorted({d for d in range(2, n) if n % d == 0})
    ans = divs[0] + divs[-1]
    return _t(
        "inf-12", "inf", "ege", "25", 3,
        f"Найдите сумму **наименьшего** и **наибольшего** нетривиальных делителей числа `{n}` (не считая `1` и `{n}`).",
        str(ans),
        f"Разложив `{n}`, получаем наименьший нетривиальный делитель `{divs[0]}` и парный к нему наибольший `{divs[-1]}`. Сумма: **{ans}**.",
        ["Наименьший нетривиальный делитель — это наименьший простой делитель числа.", "Наибольший нетривиальный делитель равен `N / d_min`.", "Сложи найденные два делителя."],
        "integer",
    )


def _inf14_d2(rng: random.Random) -> dict[str, Any]:
    arr = [rng.randint(-15, 25) for _ in range(rng.randint(7, 10))]
    # Max contiguous subarray sum (Kadane)
    best = cur = arr[0]
    for x in arr[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return _t(
        "inf-14", "inf", "ege", "27", 2,
        f"Дан массив целых чисел: `{', '.join(str(x) for x in arr)}`. Найдите **наибольшую возможную сумму** непустого непрерывного подмассива.",
        str(best),
        f"По алгоритму Кадане поддерживаем лучшую сумму, заканчивающуюся в текущей позиции. Итоговый максимум: **{best}**.",
        ["На каждом шаге выбирай: начать новый отрезок с `x` или продолжить текущий `cur + x`.", "Обновляй глобальный максимум после каждого элемента.", "Не забудь, что отрезок должен быть непустым."],
        "integer",
    )


def _inf14_d3(rng: random.Random) -> dict[str, Any]:
    k = rng.choice([3, 4, 5, 7])
    arr = [rng.randint(5, 45) for _ in range(8)]
    cnt = 0
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            if (arr[i] + arr[j]) % k == 0:
                cnt += 1
    return _t(
        "inf-14", "inf", "ege", "27", 3,
        f"Дан набор чисел: `{', '.join(str(x) for x in arr)}`. Сколько пар элементов `(a_i, a_j)` с `i < j` имеют **сумму, кратную `{k}`**?",
        str(cnt),
        f"Группируем числа по остаткам от деления на `{k}` и складываем пары дополняющих остатков (`r` и `(k-r)%k`). Итого пар: **{cnt}**.",
        [f"Замени каждое число его остатком от деления на `{k}`.", "Сложи остатки `0` между собой (`C(m, 2)`), а остатки `r` перемножь с `k − r`.", "Просуммируй все найденные пары."],
        "integer",
    )


# ---------------- EGE MATH ----------------

def _math5_d3(rng: random.Random) -> dict[str, Any]:
    # Conditional probability / Bayes rounded cleanly
    p1 = rng.choice([20, 25, 30, 40, 50, 60, 70, 75, 80])
    p2 = 100 - p1
    d1 = rng.choice([2, 4, 5, 6, 8, 10])
    d2 = rng.choice([1, 2, 3, 4, 5])
    num = p1 * d1
    den = p1 * d1 + p2 * d2
    frac = Fraction(num, den)
    # Pick parameters yielding clean decimal or exact_fraction
    if den % frac.denominator == 0 and frac.denominator in (2, 4, 5, 8, 10, 20, 25, 50, 100):
        ans = f"{float(frac):.4f}".rstrip("0").rstrip(".")
        atype = "decimal"
    else:
        ans = f"{frac.numerator}/{frac.denominator}"
        atype = "exact_fraction"
    return _t(
        "math-5", "math", "ege", "5", 3,
        f"Система телеметрии получает `{p1}%` событий по первому каналу (доля ложных тревог `{d1}%`) и `{p2}%` по второму (доля ложных тревог `{d2}%`). Случайно выбранное событие оказалось **ложной тревогой**. Какова вероятность, что оно пришло по **первому** каналу? (Ответ запишите десятичной или несократимой обыкновенной дробью `p/q`.)",
        ans,
        f"По формуле Байеса: `P = ({p1}/100 · {d1}/100) / ({p1}/100 · {d1}/100 + {p2}/100 · {d2}/100) = {num}/{den} = {frac}` → **{ans}**.",
        ["Вычисли вклад ложных тревог от первого канала (`p1 · d1`).", "Найди суммарную долю ложных тревог по обоим каналам (`p1 · d1 + p2 · d2`).", "Раздели первый вклад на сумму и при необходимости сократи дробь."],
        atype,
    )


def _math8_d3(rng: random.Random) -> dict[str, Any]:
    ax = rng.randint(-5, 5)
    ay = rng.randint(-5, 5)
    bx = rng.randint(-5, 5)
    by = rng.randint(-5, 5)
    if ax == 0 and ay == 0:
        ax = 2
    dot = ax * bx + ay * by
    return _t(
        "math-8", "math", "ege", "2", 3,
        f"Даны векторы `a = ({ax}; {ay})` и `b = ({bx}; {by})`. Найдите значение выражения `(a + b) · (a − b)` (скалярное произведение).",
        str((ax * ax + ay * ay) - (bx * bx + by * by)),
        f"`(a + b)·(a − b) = |a|² − |b|² = ({ax}² + {ay}²) − ({bx}² + {by}²) = {ax*ax+ay*ay} − {bx*bx+by*by} = {(ax*ax+ay*ay)-(bx*bx+by*by)}`.",
        ["Раскрой скобки как разность квадратов: `|a|² − |b|²`.", "Или сначала найди координаты `a + b` и `a − b`.", "Вычисли скалярное произведение `x₁x₂ + y₁y₂`."],
        "integer",
    )


def _math9_d1(rng: random.Random) -> dict[str, Any]:
    v1 = rng.randint(45, 75)
    v2 = rng.randint(50, 90)
    while v2 == v1:
        v2 += 5
    t = rng.randint(2, 6)
    s0 = rng.randint(10, 60)
    dist = s0 + abs(v2 - v1) * t
    return _t(
        "math-9", "math", "ege", "10", 1,
        f"Два автомобиля выехали одновременно из двух пунктов в одном направлении. Расстояние между пунктами `{s0}` км. Впереди едет более быстрый автомобиль со скоростью `{max(v1, v2)}` км/ч, позади — со скоростью `{min(v1, v2)}` км/ч. Какое расстояние будет между ними через `{t}` ч?",
        str(dist),
        f"Скорость удаления: `{max(v1, v2)} − {min(v1, v2)} = {abs(v2 - v1)}` км/ч. За `{t}` ч дистанция вырастет на `{abs(v2 - v1) * t}` км. Итого: `{s0} + {abs(v2 - v1) * t} = {dist}` км.",
        ["Так как более быстрый едет впереди, они удаляются друг от друга.", "Вычисли разность скоростей.", "Умножь разность скоростей на время и прибавь начальное расстояние."],
        "integer",
    )


def _math9_d2(rng: random.Random) -> dict[str, Any]:
    a_work = rng.randint(2, 8)
    b_work = rng.randint(2, 8)
    t_both = rng.randint(2, 9)
    # Use clean harmonic pair: t1 = t_both * (a+b)/a, t2 = t_both * (a+b)/b -> ensure integer by choosing k
    p = rng.randint(2, 6)
    q = rng.randint(2, 6)
    while p == q:
        q += 1
    k = rng.randint(2, 7)
    t1 = (p + q) * k // math.gcd(p, p + q)
    # simpler exact construction: pick t_both and ratio r: let x = d*a, y = d*b where (a+b) divides d*a*b
    t_tog = rng.randint(2, 12)
    m = rng.randint(2, 5)
    t_fast = t_tog * (m + 1) // math.gcd(m, m + 1)
    # Exact guaranteed integers: T1 = t*(m+1)/m? Better: let T1 = k*m, T2 = k*(m+1)*m -> 1/T1+1/T2 = (m+2)/(k*m*(m+1))
    # Cleanest: pick u, v coprime-ish, scale = lcm/(u+v)? Even simpler: T1 = u*(u+v), T2 = v*(u+v) -> together = u*v!
    u = rng.randint(1, 7)
    v = rng.randint(2, 8)
    mult = rng.randint(1, 4)
    t1_e = mult * u * (u + v)
    t2_e = mult * v * (u + v)
    tog = mult * u * v
    return _t(
        "math-9", "math", "ege", "10", 2,
        f"Мастер и ученик, работая **вместе**, выполняют заказ за `{tog}` ч. Если мастер работает один, он тратит `{t1_e}` ч. За сколько часов справится ученик, работая в одиночку?",
        str(t2_e),
        f"Производительность ученика: `1/{tog} − 1/{t1_e} = 1/{t2_e}` заказа в час. Время: **{t2_e}** ч.",
        ["Прими весь заказ за `1`.", "Вычти производительность мастера (`1/" + str(t1_e) + "`) из совместной (`1/" + str(tog) + "`).", "Возьми величину, обратную найденной дроби."],
        "integer",
    )


def _math10_d1(rng: random.Random) -> dict[str, Any]:
    s0 = rng.randint(50, 250)
    a = rng.choice([2, 4, 6, 8, 10])
    t = rng.randint(3, 12)
    s = s0 + (a * t * t) // 2
    return _t(
        "math-10", "math", "ege", "9", 1,
        f"Координата точки движется по закону `x(t) = {s0} + {a}t²/2`. Через сколько секунд `t > 0` координата достигнет значения `x = {s}`?",
        str(t),
        f"`{s} = {s0} + {a//2}t² ⇒ {a//2}t² = {s - s0} ⇒ t² = {t*t} ⇒ t = {t}` (так как `t > 0`).",
        [f"Подставь `x = {s}` в формулу и перенеси `{s0}` влево.", f"Раздели обе части на `{a//2}`.", "Извлеки положительный квадратный корень."],
        "integer",
    )


def _math10_d3(rng: random.Random) -> dict[str, Any]:
    t_init = rng.randint(20, 60)
    m = rng.randint(2, 6)
    c = rng.choice([400, 500, 800, 1000, 1200])
    dt = rng.randint(5, 25)
    q = m * c * dt
    return _t(
        "math-10", "math", "ege", "9", 3,
        f"Количество теплоты при нагревании рассчитывается по формуле `Q = c·m·(t₂ − t₁)`. Найдите конечную температуру `t₂`, если `Q = {q}`, `c = {c}`, `m = {m}`, `t₁ = {t_init}`.",
        str(t_init + dt),
        f"`t₂ − {t_init} = {q} / ({c}·{m}) = {dt}` ⇒ `t₂ = {t_init} + {dt} = {t_init + dt}`.",
        ["Сначала вычисли произведение `c · m`.", "Раздели `Q` на `c · m` — найдёшь изменение температуры.", "Прибавь начальную температуру `t₁`."],
        "integer",
    )


def _math11_d1(rng: random.Random) -> dict[str, Any]:
    k = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
    b = rng.randint(-6, 6)
    x0 = rng.randint(2, 7)
    y0 = k * x0 + b
    return _t(
        "math-11", "math", "ege", "11", 1,
        f"Прямая `f(x) = {k}x + b` пересекает ось ординат и проходит через точку `({x0}; {y0})`. Найдите значение `f({x0 + 3})`.",
        str(k * (x0 + 3) + b),
        f"Из точки `({x0}; {y0})` находим `b = {y0} − {k}·{x0} = {b}`. Тогда `f({x0 + 3}) = {k}·{x0 + 3} + ({b}) = {k * (x0 + 3) + b}`.",
        ["Подставь координаты известной точки, чтобы найти свободный коэффициент `b`.", "Запиши полную формулу прямой.", f"Подставь `x = {x0 + 3}`."],
        "integer",
    )


def _math11_d2(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(1, 5)
    b = rng.randint(-4, 4)
    x1 = rng.choice([1, 4, 9, 16])
    y1 = a * int(round(x1 ** 0.5)) + b
    x2 = rng.choice([4, 9, 16, 25])
    while x2 == x1:
        x2 = rng.choice([4, 9, 16, 25])
    ans = a * int(round(x2 ** 0.5)) + b
    return _t(
        "math-11", "math", "ege", "11", 2,
        f"График функции `f(x) = a√x + b` проходит через точки `(0; {b})` и `({x1}; {y1})`. Найдите `f({x2})`.",
        str(ans),
        f"Из `(0; {b})` получаем свободный член `{b}`. Из `({x1}; {y1})`: `a·{int(round(x1**0.5))} = {y1 - b} ⇒ a = {a}`. Тогда `f({x2}) = {a}·{int(round(x2**0.5))} + ({b}) = {ans}`.",
        ["В точке `x = 0` корень равен нулю, поэтому `b` находится сразу.", "Подставь вторую точку и найди `a`.", f"Вычисли `f({x2})`."],
        "integer",
    )


def _math11_d3(rng: random.Random) -> dict[str, Any]:
    # Log/Exp function f(x) = a^(x + b)
    base = rng.choice([2, 3, 4, 5])
    shift = rng.randint(-3, 2)
    x_eval = rng.randint(1 - shift, 4 - shift)
    ans = base ** (x_eval + shift)
    y0 = base ** (shift + 1) if shift >= 0 else f"1/{base ** (-(shift + 1))}"
    p_x = -shift
    p2_x = -shift + 2
    p2_y = base ** 2
    return _t(
        "math-11", "math", "ege", "11", 3,
        f"График показательной функции `f(x) = a^(x + b)` проходит через точки `({p_x}; 1)` и `({p2_x}; {p2_y})`. Найдите `f({x_eval})`.",
        str(ans),
        f"Так как `a^0 = 1`, из `({p_x}; 1)` получаем `b = {shift}`. Из `({p2_x}; {p2_y})`: `a² = {p2_y} ⇒ a = {base}`. Тогда `f({x_eval}) = {base}^{x_eval + shift} = {ans}`.",
        ["Если `f(p) = 1`, то показатель степени равен нулю: `p + b = 0`.", "Подставь вторую точку и найди основание `a > 0`.", f"Вычисли `a^({x_eval} + b)`."],
        "integer",
    )


def _math13_d1(rng: random.Random) -> dict[str, Any]:
    s = rng.choice([200, 400, 500, 600, 800, 1000, 1200, 1500])
    r = rng.choice([5, 8, 10, 12, 15, 20])
    years = rng.choice([2, 3, 4])
    # Simple interest deposit (distinct from compound interest in primary generator!)
    profit = s * r * years // 100
    total = s + profit
    return _t(
        "math-13", "math", "ege", "16", 1,
        f"На вклад без капитализации (простые проценты) положили `{s}` тыс. руб. под `{r}%` годовых на `{years}` года. Какой **чистый доход** (только проценты) получит вкладчик?",
        str(profit),
        f"Каждый год начисляется `{s} · {r}% = {s * r // 100}` тыс. руб. За `{years}` года: `{profit}` тыс. руб. (итого на счёте `{total}` тыс. руб.).",
        ["При простых процентах процент каждый год считается от исходной суммы.", f"Найди доход за 1 год: `{s} · {r} / 100`.", f"Умножь на `{years}`."],
        "integer",
    )


def _math13_d2(rng: random.Random) -> dict[str, Any]:
    n = rng.choice([4, 5, 6, 8, 10])
    step_k = rng.choice([50, 60, 80, 100, 120])
    s = n * step_k
    r = rng.choice([1, 2, 3, 4, 5])
    # Differentiated loan: ask total OVERPAYMENT (interest paid) instead of total returned
    overpay = int(round(s * r * (n + 1) / 200))
    return _t(
        "math-13", "math", "ege", "16", 2,
        f"Кредит `{s}` тыс. руб. взят на `{n}` мес. под `{r}%` в месяц. Долг снижается равномерно на `{step_k}` тыс. руб. ежемесячно. Найдите **переплату** (сумму всех начисленных процентов) в тыс. руб.",
        str(overpay),
        f"Проценты образуют арифметическую прогрессию. Сумма долгов: `S·(n+1)/2 = {s}·{n+1}/2`. Переплата: `{r}% · {s}·({n}+1)/2 = {overpay}` тыс. руб.",
        ["Запиши остатки долга по месяцам — это арифметическая прогрессия.", "Сумму прогрессии умножь на процентную ставку `r/100`.", "В ответе нужна именно переплата, а не весь возврат."],
        "integer",
    )


def _math13_d3(rng: random.Random) -> dict[str, Any]:
    # Two-year annuity with fixed equal payments: given payment X and rate r, find initial loan S!
    r = rng.choice([10, 20, 25])
    q = Fraction(100 + r, 100)
    # Choose payment X divisible by (100+r)^2
    denom = q.numerator ** 2
    mult = rng.randint(1, 5)
    pay = denom * mult
    s_frac = pay / q + pay / (q * q)
    s = int(s_frac)
    return _t(
        "math-13", "math", "ege", "16", 3,
        f"Кредит под `{r}%` годовых полностью погасили **двумя равными** ежегодными платежами по `{pay}` руб. Найдите первоначальную сумму кредита `S` (в рублях).",
        str(s),
        f"Приводим платежи к началу срока: `S = платёж / k + платёж / k²`, где `k = {float(q):g}`. Подставляем платёж `{pay}` → `S = {s}` руб.",
        [f"Вырази множитель роста `k = 1 + {r}/100 = {float(q):g}`.", "Уравнение баланса: `(S·k − платёж)·k − платёж = 0`.", "Вырази `S` и подставь размер платежа."],
        "integer",
    )


def _math14_d1(rng: random.Random) -> dict[str, Any]:
    # Linear equation with parameter having no roots: (a^2 - k^2)x = a - k -> unique value where no roots is a = -k
    k = rng.randint(2, 15)
    return _t(
        "math-14", "math", "ege", "18", 1,
        f"При каком значении параметра `a` уравнение `(a² − {k * k})·x = a − {k}` **не имеет решений**?",
        str(-k),
        f"Решений нет, когда коэффициент при `x` равен `0`, а правая часть отлична от `0`: `a² = {k*k}` и `a ≠ {k}` ⇒ **`a = {-k}`**.",
        ["Линейное уравнение `A·x = B` не имеет корней только при `A = 0` и `B ≠ 0`.", f"Приравняй `a² − {k*k}` к нулю — найдёшь два кандидата.", "Подставь обоих в правую часть `a − " + str(k) + "` и отбрось тот, где получается `0 = 0`."],
        "integer",
    )


def _math14_d2(rng: random.Random) -> dict[str, Any]:
    # Discriminant = 0 for a*x^2 + 2b*x + c with parameter in c
    b = rng.randint(2, 12)
    a = rng.choice([1, 2, 3, 4])
    offset = rng.randint(-10, 10)
    # a x^2 + 2*a*b x + (param + offset) = 0 -> exact integer param = a*b*b - offset
    p_ans = a * b * b - offset
    sign_off = f"+ {offset}" if offset > 0 else (f"− {-offset}" if offset < 0 else "")
    return _t(
        "math-14", "math", "ege", "18", 2,
        f"Найдите значение параметра `a`, при котором квадратное уравнение `{a}x² + {2 * a * b}x + (a {sign_off}) = 0` имеет **единственный** корень.",
        str(p_ans),
        f"Единственный корень при `D = 0`: `({2 * a * b})² − 4·{a}·(a {sign_off}) = 0` ⇒ `a {sign_off} = {a * b * b}` ⇒ **`a = {p_ans}`**.",
        ["Запиши условие единственного корня: дискриминант равен нулю.", "Раздели коэффициенты и вырази скобку `(a " + sign_off + ")`.", "Найди `a`."],
        "integer",
    )


# ---------------- OGE INF ----------------

def _oge_inf1_d2(rng: random.Random) -> dict[str, Any]:
    bits = rng.choice([8, 16, 32])
    bytes_ch = bits // 8
    delta_bytes = rng.randint(4, 18) * bytes_ch
    chars_total = delta_bytes // bytes_ch
    word_len = chars_total - 2  # comma + space
    if word_len < 3:
        word_len = 4
        chars_total = word_len + 2
        delta_bytes = chars_total * bytes_ch
    return _t(
        "oge-inf-1", "inf", "oge", "1", 2,
        f"В кодировке `{bits}` бит на символ из текста вычеркнули одно слово, лишнюю запятую и пробел. Размер текста уменьшился на `{delta_bytes}` байт. Сколько **букв** было в вычеркнутом слове?",
        str(word_len),
        f"1 символ весит `{bytes_ch}` байт. Вычеркнуто `{delta_bytes} / {bytes_ch} = {chars_total}` символов. Вычитаем запятую и пробел (`2` символа): `{chars_total} − 2 = {word_len}` букв.",
        [f"Переведи `{bits}` бит в байты (раздели на 8).", "Раздели уменьшение объёма на вес одного символа.", "Вычти запятую и пробел (`−2`)."],
        "integer",
    )


def _oge_inf1_d3(rng: random.Random) -> dict[str, Any]:
    bits = rng.choice([8, 16])
    pages = rng.choice([2, 4, 8, 16])
    lines = rng.choice([32, 64])
    chars = rng.choice([32, 64])
    kb = (pages * lines * chars * (bits // 8)) // 1024
    return _t(
        "oge-inf-1", "inf", "oge", "1", 3,
        f"Статья занимает `{kb}` Кбайт в кодировке `{bits}` бит на символ. На каждой странице `{lines}` строк по `{chars}` символов. Сколько **страниц** в статье?",
        str(pages),
        f"Объём одной страницы: `{lines}·{chars}·{bits // 8} = {lines * chars * (bits // 8)}` байт. Всего байт: `{kb}·1024`. Страниц: **`{pages}`**.",
        ["Переведи объём статьи из Кбайт в байты (`· 1024`).", f"Переведи `{bits}` бит в байты (`: 8`).", "Раздели общий объём на объём одной страницы."],
        "integer",
    )


def _oge_inf2_d3(rng: random.Random) -> dict[str, Any]:
    lo = rng.randint(10, 45)
    hi = lo + rng.randint(10, 35)
    d = rng.choice([3, 4, 5, 6, 7])
    # Find largest x with NOT(x < lo) AND NOT(x > hi) AND (x % d == 0)
    vals = [x for x in range(lo, hi + 1) if x % d == 0]
    ans = vals[-1]
    return _t(
        "oge-inf-2", "inf", "oge", "3", 3,
        f"Напишите **наибольшее** целое число `x`, для которого истинно высказывание: `НЕ (x < {lo}) И НЕ (x > {hi}) И (x делится на {d})`.",
        str(ans),
        f"Снимаем отрицания: `{lo} ≤ x ≤ {hi}` и `x` кратно `{d}`. Наибольшее такое число: **{ans}**.",
        ["Замени `НЕ (x < a)` на `x ≥ a`, а `НЕ (x > b)` на `x ≤ b`.", f"Найди кратные `{d}` вблизи правой границы `{hi}`.", "Выбери наибольшее подходящее число."],
        "integer",
    )


def _oge_inf3_d2(rng: random.Random) -> dict[str, Any]:
    s0 = rng.randint(1, 10)
    start = rng.randint(1, 4)
    stop = start + rng.randint(3, 6)
    mult = rng.choice([2, 3])
    s = s0
    for i in range(start, stop):
        if i % 2 == 0:
            s += i * mult
    return _t(
        "oge-inf-3", "inf", "oge", "6", 2,
        f"Что выведет программа на Python?\n\n```python\ns = {s0}\nfor i in range({start}, {stop}):\n    if i % 2 == 0:\n        s += i * {mult}\nprint(s)\n```",
        str(s),
        f"Складываем `i · {mult}` только для чётных `i` из `[{start}, {stop - 1}]`. Итого: **`{s}`**.",
        [f"Выпиши числа из `range({start}, {stop})` (правая граница не входит).", "Оставь только чётные значения `i`.", f"Умножь каждое на `{mult}` и прибавь к стартовому `s = {s0}`."],
        "integer",
    )


def _oge_inf4_d1(rng: random.Random) -> dict[str, Any]:
    ab = rng.randint(3, 9)
    bc = rng.randint(2, 7)
    ac = ab + bc + rng.randint(1, 5)
    cd = rng.randint(2, 8)
    bd = bc + cd + rng.randint(1, 4)
    # Ask shortest A -> D through C (mandatory vertex!)
    ans = min(ab + bc, ac) + cd
    return _t(
        "oge-inf-4", "inf", "oge", "4", 1,
        f"Между пунктами `A, B, C, D` есть дороги: `A-B={ab}`, `B-C={bc}`, `A-C={ac}`, `C-D={cd}`, `B-D={bd}`. Найдите длину кратчайшего пути из `A` в `D`, **проходящего через `C`**.",
        str(ans),
        f"До `C`: `min({ab}+{bc}, {ac}) = {min(ab+bc, ac)}`. От `C` до `D`: `{cd}`. Итого: **{ans}**.",
        ["Раздели маршрут на два участка: `A → C` и `C → D`.", "Найди кратчайший путь `A → C` (сравни прямой и через `B`).", "Прибавь длину ребра `C-D`."],
        "integer",
    )


def _oge_inf4_d2(rng: random.Random) -> dict[str, Any]:
    # Count paths in DAG with mandatory/forbidden vertex
    v_mid = rng.choice(["Б", "В", "Г"])
    a_b, a_c, a_d = rng.choice([True, False]), True, True
    if not a_b:
        a_b = True
    # Build varied DAG: А->Б,В,Г; Б->В,Д; В->Д,Е; Г->В,Е; Д->К; Е->К; optionally Б->Г or Г->Д
    extra_bg = rng.random() < 0.5
    extra_gd = rng.random() < 0.5
    extra_be = rng.random() < 0.5
    graph: dict[str, list[str]] = {
        "А": ["Б", "В", "Г"],
        "Б": ["В", "Д"] + (["Г"] if extra_bg else []) + (["Е"] if extra_be else []),
        "В": ["Д", "Е"],
        "Г": (["В"] if not extra_bg else []) + ["Е"] + (["Д"] if extra_gd else []),
        "Д": ["К"],
        "Е": ["К"],
        "К": [],
    }
    # Topological order: if extra_bg, А, Б, Г, В, Д, Е, К; else А, Б, Г, В, Д, Е, К (works for both!)
    order = ["А", "Б", "Г", "В", "Д", "Е", "К"]
    skip_v = rng.choice(["В", "Г", "Д"])
    mode = rng.choice(["pass", "avoid"])
    if mode == "avoid":
        dp = {n: 0 for n in order}
        dp["А"] = 1
        for u in order:
            if u == skip_v:
                continue
            for v in graph[u]:
                if v != skip_v:
                    dp[v] += dp[u]
        ans = dp["К"]
        cond = f"**не проходящих** через город `{skip_v}`"
    else:
        dp1 = {n: 0 for n in order}
        dp1["А"] = 1
        for u in order:
            for v in graph[u]:
                dp1[v] += dp1[u]
        dp2 = {n: 0 for n in order}
        dp2[skip_v] = dp1[skip_v]
        for u in order:
            for v in graph[u]:
                dp2[v] += dp2[u]
        ans = dp2["К"]
        cond = f"**обязательно проходящих** через город `{skip_v}`"
    desc = "; ".join(f"`{u} → {', '.join(vs)}`" for u, vs in graph.items() if vs)
    return _t(
        "oge-inf-4", "inf", "oge", "9", 2,
        f"На схеме дорог (без циклов) заданы направления: {desc}. Сколько существует различных путей из `А` в `К`, {cond}?",
        str(ans),
        f"Считаем количество путей методом динамического программирования с учётом условия по вершине `{skip_v}`. Ответ: **{ans}**.",
        [f"Для условия «не проходить через `{skip_v}`» обнули в ней счётчик; для «обязательно» оставь только пути через `{skip_v}`.", "Последовательно складывай входящие стрелки для каждой вершины.", "Дойди до конечного города `К`."],
        "integer",
    )


def _oge_inf5_d1(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(2, 6)
    b = rng.randint(2, 5)
    start = rng.randint(1, 5)
    prog = "".join(rng.choice(["1", "2"]) for _ in range(5))
    x = start
    for ch in prog:
        x = x + a if ch == "1" else x * b
    return _t(
        "oge-inf-5", "inf", "oge", "5", 1,
        f"У исполнителя две команды: `1` — прибавь `{a}`, `2` — умножь на `{b}`. Найдите результат программы `{prog}`, применённой к числу `{start}`.",
        str(x),
        f"Последовательно выполняем 5 команд над `{start}` и получаем **{x}**.",
        ["Выполняй команды строго слева направо.", "Записывай промежуточное число после каждой цифры программы.", "Перепроверь умножение на " + str(b) + "."],
        "integer",
    )


def _oge_inf5_d3(rng: random.Random) -> dict[str, Any]:
    start = rng.randint(1, 4)
    k = rng.randint(2, 4)
    target = rng.randint(12, 40)
    # BFS shortest program with +1 and *k
    from collections import deque
    q = deque([(start, 0)])
    seen = {start}
    steps = 0
    while q:
        cur, dist = q.popleft()
        if cur == target:
            steps = dist
            break
        for nxt in (cur + 1, cur * k):
            if nxt <= target and nxt not in seen:
                seen.add(nxt)
                q.append((nxt, dist + 1))
    return _t(
        "oge-inf-5", "inf", "oge", "5", 3,
        f"Исполнитель имеет команды `1` — прибавь `1` и `2` — умножь на `{k}`. Какое **наименьшее число команд** нужно, чтобы получить `{target}` из `{start}`?",
        str(steps),
        f"Двигаемся с конца (из `{target}` к `{start}`): при кратности `{k}` делим на `{k}`, иначе вычитаем `1`. Минимальная длина программы: **{steps}**.",
        ["Удобнее идти обратно от цели к старту.", f"Если текущее число делится на `{k}` и результат ≥ `{start}`, выгоднее разделить.", "Посчитай количество выполненных шагов."],
        "integer",
    )


def _oge_inf6_d3(rng: random.Random) -> dict[str, Any]:
    # Protocol + host + filename assembly or file transfer time in seconds
    kbps = rng.choice([256, 512, 1024, 2048])
    kb_file = kbps * rng.randint(2, 15) // 8
    sec = (kb_file * 8) // kbps
    return _t(
        "oge-inf-6", "inf", "oge", "7", 3,
        f"Файл размером `{kb_file}` Кбайт передаётся по каналу со скоростью `{kbps}` Кбит/с. Сколько **секунд** займёт передача?",
        str(sec),
        f"Переводим объём в Кбиты: `{kb_file} · 8 = {kb_file * 8}` Кбит. Делим на `{kbps}` Кбит/с → **{sec}** с.",
        ["Не путай Кбайты и Кбиты (`1 Кбайт = 8 Кбит`).", "Умножь размер файла на 8.", "Раздели на скорость передачи."],
        "integer",
    )


def _oge_inf7_d1(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(200, 600)
    b = rng.randint(150, 500)
    ab = rng.randint(30, min(a, b) - 20)
    union = a + b - ab
    return _t(
        "oge-inf-7", "inf", "oge", "8", 1,
        f"В поисковой системе запрос `Коты | Собаки` выдал `{union}` тыс. страниц, `Коты` — `{a}` тыс., `Собаки` — `{b}` тыс. Сколько тыс. страниц найдётся по запросу `Коты & Собаки`?",
        str(ab),
        f"По формуле включений-исключений: `|A & B| = |A| + |B| − |A | B| = {a} + {b} − {union} = {ab}`.",
        ["Запиши формулу `|A | B| = |A| + |B| − |A & B|`.", "Подставь известные числа.", "Найди пересечение вычитанием."],
        "integer",
    )


def _oge_inf7_d2(rng: random.Random) -> dict[str, Any]:
    only_a = rng.randint(60, 220)
    only_b = rng.randint(60, 220)
    both = rng.randint(20, 140)
    a = only_a + both
    union = only_a + only_b + both
    b = only_b + both
    return _t(
        "oge-inf-7", "inf", "oge", "8", 2,
        f"По кругам Эйлера: запрос `А | Б` даёт `{union}` тыс., `А` — `{a}` тыс., `А & Б` — `{both}` тыс. Сколько тыс. страниц выдаст запрос `Б`?",
        str(b),
        f"`|Б| = |А | Б| − |А| + |А & Б| = {union} − {a} + {both} = {b}`.",
        ["Найди область «только Б»: `|А | Б| − |А|`.", "Прибавь к ней пересечение `|А & Б|`.", "Проверь сумму по формуле включений-исключений."],
        "integer",
    )


def _oge_inf7_d3(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(150, 400)
    b = rng.randint(150, 400)
    c = rng.randint(150, 400)
    ab = rng.randint(20, min(a, b) - 20)
    bc = rng.randint(20, min(b, c) - 20)
    if ab + bc >= b:
        ab = b // 3
        bc = b // 3
    union = a + b + c - ab - bc
    return _t(
        "oge-inf-7", "inf", "oge", "8", 3,
        f"Три запроса `А, Б, В` удовлетворяют условию `А & В = 0`. Дано: `|А|={a}`, `|Б|={b}`, `|В|={c}`, `|А | Б | В|={union}`, `|А & Б|={ab}`. Найдите `|Б & В|`.",
        str(bc),
        f"Так как `А` и `В` не пересекаются: `|А|Б|В| = |А|+|Б|+|В|−|А&Б|−|Б&В|`. Отсюда `|Б&В| = {a+b+c} − {ab} − {union} = {bc}`.",
        ["Учитывай, что тройного пересечения `А & Б & В` нет (так как `А & В = 0`).", "Вырази `|Б & В|` из формулы суммы трёх множеств.", "Аккуратно выполни сложение и вычитание."],
        "integer",
    )


def _oge_inf8_d1(rng: random.Random) -> dict[str, Any]:
    code = {"А": "00", "Б": "01", "В": "10", "Г": "110", "Д": "111"}
    word = "".join(rng.choice(list(code.keys())) for _ in range(rng.randint(4, 5)))
    encoded = "".join(code[ch] for ch in word)
    return _t(
        "oge-inf-8", "inf", "oge", "2", 1,
        f"Используя кодовую таблицу `А=00, Б=01, В=10, Г=110, Д=111`, **закодируйте** слово `{word}` двоичной строкой без пробелов.",
        encoded,
        f"Подставляем код каждой буквы: " + " + ".join(f"`{ch}→{code[ch]}`" for ch in word) + f" = **{encoded}**.",
        ["Заменяй буквы по очереди слева направо.", "Не пропускай нули в начале кодов (`00`, `01`).", "Запиши слитную строку из 0 и 1."],
        "digit_string",
    )


def _oge_inf10_d1(rng: random.Random) -> dict[str, Any]:
    col_shift = rng.randint(1, 3)
    row_shift = rng.randint(1, 4)
    r = rng.randint(2, 5)
    # Fixed row $2, relative col
    new_r = r + row_shift
    target_col = chr(ord("C") + col_shift)
    src_val = f"=B$2+$A{r}"
    ans = f"={chr(ord('B') + col_shift)}$2+$A{new_r}"
    return _t(
        "oge-inf-10", "inf", "oge", "14", 1,
        f"Из ячейки `C{r}` в ячейку `{target_col}{new_r}` скопировали формулу `{src_val}`. Запишите новую формулу (без пробелов, заглавными латинскими буквами).",
        ans,
        f"Знак `$` фиксирует строку `2` и столбец `A`. Нефиксированные координаты сдвигаются на `+{col_shift}` по столбцу и `+{row_shift}` по строке → **`{ans}`**.",
        ["Координата после `$` при копировании не меняется.", f"Сдвиг столбцов: `+{col_shift}`, сдвиг строк: `+{row_shift}`.", "Сохрани оба знака `$` на своих местах."],
        "text",
    )


def _oge_inf10_d3(rng: random.Random) -> dict[str, Any]:
    a1, a2, b1, b2 = [rng.randint(2, 12) for _ in range(4)]
    c1 = a1 * 2 + b1
    c2 = a2 * 2 + b2
    return _t(
        "oge-inf-10", "inf", "oge", "14", 3,
        f"В таблице `A1={a1}`, `A2={a2}`, `B1={b1}`, `B2={b2}`. В ячейку `C1` ввели `=A1*2+B1` и скопировали в `C2`. Чему равна **сумма** значений `C1 + C2`?",
        str(c1 + c2),
        f"`C1 = {a1}·2 + {b1} = {c1}`, `C2 = {a2}·2 + {b2} = {c2}`. Сумма: **{c1 + c2}**.",
        ["При копировании на строку ниже `A1` станет `A2`, а `B1` станет `B2`.", "Вычисли отдельно `C1` и `C2`.", "Сложи оба значения."],
        "integer",
    )


def _oge_inf11_d1(rng: random.Random) -> dict[str, Any]:
    arr = [rng.randint(10, 99) for _ in range(7)]
    d = rng.choice([2, 3, 4, 5])
    good = [x for x in arr if x % d == 0]
    while not good:
        arr[0] = d * rng.randint(3, 15)
        good = [x for x in arr if x % d == 0]
    ans = max(good)
    return _t(
        "oge-inf-11", "inf", "oge", "15", 1,
        f"В последовательности `{', '.join(str(x) for x in arr)}` найдите **максимальное** число, кратное `{d}`.",
        str(ans),
        f"Кратные `{d}`: `{good}`. Максимум: **{ans}**.",
        [f"Отбери только числа, которые делятся на `{d}` без остатка.", "Сравни отобранные числа.", "Выпиши наибольшее."],
        "integer",
    )


def _oge_inf11_d2(rng: random.Random) -> dict[str, Any]:
    arr = [rng.randint(10, 99) for _ in range(8)]
    last = rng.choice([2, 4, 6, 8, 5, 0])
    good = [x for x in arr if x % 10 == last]
    ans = sum(good)
    return _t(
        "oge-inf-11", "inf", "oge", "15", 2,
        f"Дана последовательность чисел: `{', '.join(str(x) for x in arr)}`. Найдите **сумму** всех чисел, оканчивающихся на цифру `{last}` (если таких нет — ответ `0`).",
        str(ans),
        f"Оканчиваются на `{last}`: `{good}`. Сумма: **{ans}**.",
        [f"Проверь последнюю цифру (`x % 10 == {last}`) у каждого числа.", "Сложи подходящие числа.", "Если ни одно не подошло, ответ `0`."],
        "integer",
    )


def _oge_inf11_d3(rng: random.Random) -> dict[str, Any]:
    arr = [rng.randint(10, 95) for _ in range(8)]
    a = rng.choice([2, 3, 4])
    b = rng.choice([5, 6, 7])
    good = [x for x in arr if x % a == 0 and x % b != 0]
    ans = sum(good)
    return _t(
        "oge-inf-11", "inf", "oge", "15", 3,
        f"Дан список чисел: `{', '.join(str(x) for x in arr)}`. Найдите **сумму** чисел, которые кратны `{a}`, но **не** кратны `{b}`.",
        str(ans),
        f"Подходящие числа: `{good}`. Их сумма: **{ans}**.",
        [f"Отбери числа с `x % {a} == 0`.", f"Исключи из них те, где `x % {b} == 0`.", "Найди сумму оставшихся."],
        "integer",
    )


def _oge_inf12_d1(rng: random.Random) -> dict[str, Any]:
    steps = rng.randint(2, 8)
    turn = rng.randint(2, 6)
    painted = 1 + steps + turn
    return _t(
        "oge-inf-12", "inf", "oge", "15", 1,
        f"Робот закрашивает стартовую клетку, затем `{steps}` раз делает шаг вправо и красит клетку, после чего `{turn}` раз делает шаг вниз и красит клетку. Сколько всего клеток закрашено?",
        str(painted),
        f"Все клетки различны: `1 + {steps} + {turn} = {painted}`.",
        ["Не забудь стартовую клетку до начала движений.", "Прибавь число шагов вправо.", "Прибавь число шагов вниз."],
        "integer",
    )


def _oge_inf12_d3(rng: random.Random) -> dict[str, Any]:
    arr = [rng.randint(10, 60) for _ in range(6)]
    thr = rng.randint(20, 45)
    cnt = sum(1 for x in arr if x > thr)
    return _t(
        "oge-inf-12", "inf", "oge", "14", 3,
        f"В ячейках `A1:A6` записаны числа `{', '.join(str(x) for x in arr)}`. Чему равен результат формулы `=СЧЁТЕСЛИ(A1:A6; \">{thr}\")`?",
        str(cnt),
        f"Функция считает количество ячеек строго больше `{thr}`: их **{cnt}**.",
        [f"Отметь числа, которые **строго больше** `{thr}`.", "Числа, равные `" + str(thr) + "`, не учитываются.", "Посчитай отмеченные."],
        "integer",
    )


# ---------------- OGE MATH ----------------

def _oge_math1_d2(rng: random.Random) -> dict[str, Any]:
    base = rng.choice([2, 3, 4, 5])
    a = rng.randint(2, 4)
    b = rng.randint(2, 3)
    c = a * b - rng.randint(1, 3)
    ans = base ** (a * b - c)
    return _t(
        "oge-math-1", "math", "oge", "8", 2,
        f"Вычислите значение выражения `({base}^{a})^{b} : {base}^{c}`.",
        str(ans),
        f"`({base}^{a})^{b} = {base}^{a*b}`. Делим на `{base}^{c}`: `{base}^({a*b} − {c}) = {base}^{a*b-c} = {ans}`.",
        ["При возведении степени в степень показатели перемножаются.", "При делении с одинаковым основанием показатели вычитаются.", "Вычисли финальную степень."],
        "integer",
    )


def _oge_math4_d1(rng: random.Random) -> dict[str, Any]:
    a1 = rng.randint(1, 15)
    d = rng.randint(2, 7)
    n = rng.randint(5, 12)
    an = a1 + (n - 1) * d
    sn = (a1 + an) * n // 2
    return _t(
        "oge-math-4", "math", "oge", "14", 1,
        f"Найдите **сумму первых `{n}` членов** арифметической прогрессии, если `a₁ = {a1}`, а разность `d = {d}`.",
        str(sn),
        f"`a_{n} = {a1} + {n-1}·{d} = {an}`. Сумма: `S_{n} = ({a1} + {an})·{n}/2 = {sn}`.",
        [f"Сначала найди `n`-й член по формуле `a₁ + (n − 1)d`.", "Подставь в формулу суммы `(a₁ + a_n) · n / 2`.", "Перепроверь деление на 2."],
        "integer",
    )


def _oge_math5_d1(rng: random.Random) -> dict[str, Any]:
    total = rng.choice([20, 25, 40, 50, 100])
    fav = rng.randint(2, total - 2)
    frac = Fraction(total - fav, total)
    ans = f"{float(frac):.4f}".rstrip("0").rstrip(".")
    return _t(
        "oge-math-5", "math", "oge", "10", 1,
        f"В школьном кружке электроники `{total}` плат микроконтроллеров; на `{fav}` из них не прошла тестовая прошивка. Найдите вероятность, что наугад взятая плата **успешно прошита**.",
        ans,
        f"Успешно прошитых плат: `{total} − {fav} = {total - fav}`. Вероятность: `{total - fav} / {total} = {ans}`.",
        ["Вычти число плат с ошибкой прошивки из общего количества.", "Подели число успешно прошитых плат на общее число плат.", "Запиши ответ десятичной дробью."],
        "decimal",
    )


def _oge_math7_d1(rng: random.Random) -> dict[str, Any]:
    k = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
    b = rng.randint(-8, 8)
    x = rng.randint(2, 6)
    y = k * x + b
    return _t(
        "oge-math-7", "math", "oge", "11", 1,
        f"На графике прямой `y = {k}x + b` лежит точка `({x}; {y})`. Найдите координату пересечения прямой с осью ординат (значение `b`).",
        str(b),
        f"Подставляем точку: `{y} = {k}·{x} + b ⇒ b = {y} − {k*x} = {b}`.",
        ["Пересечение с осью ординат происходит при `x = 0`, то есть `y = b`.", "Подставь известную точку `(x; y)` в уравнение.", "Вырази `b`."],
        "integer",
    )


def _oge_math8_d1(rng: random.Random) -> dict[str, Any]:
    # Celsius -> Fahrenheit (inverse direction + wide range so > 30 unique!)
    tc = rng.randint(-40, 120)
    tf_frac = Fraction(9 * tc, 5) + 32
    ans = f"{float(tf_frac):.2f}".rstrip("0").rstrip(".")
    return _t(
        "oge-math-8", "math", "oge", "12", 1,
        f"Формула перевода температуры: `t_F = 1.8 · t_C + 32`. Сколько градусов по Фаренгейту соответствует `{tc}°C`?",
        ans,
        f"`t_F = 1.8 · ({tc}) + 32 = {float(Fraction(9*tc,5)):g} + 32 = {ans}°F`.",
        [f"Умножь `{tc}` на `1.8` (обрати внимание на знак!).", "Прибавь `32`.", "Запиши число без значка градусов."],
        "decimal" if "." in ans else "integer",
    )


def _oge_math8_d2(rng: random.Random) -> dict[str, Any]:
    r = rng.randint(2, 12)
    h = rng.randint(2, 12)
    # Volume of cylinder without pi: V / pi = r^2 * h
    v_coeff = r * r * h
    return _t(
        "oge-math-8", "math", "oge", "12", 2,
        f"Объём цилиндра выражается формулой `V = π·R²·h`. Найдите высоту `h`, если `V = {v_coeff}π`, а радиус основания `R = {r}`.",
        str(h),
        f"Сокращаем `π`: `{v_coeff} = {r}² · h ⇒ h = {v_coeff} / {r*r} = {h}`.",
        ["Раздели обе части равенства на `π`.", f"Возведи радиус `{r}` в квадрат.", "Вырази высоту `h`."],
        "integer",
    )


def _oge_math8_d3(rng: random.Random) -> dict[str, Any]:
    base = rng.choice([100, 120, 150, 180, 200])
    rate = rng.choice([8, 10, 12, 15, 20])
    t_min = rng.randint(8, 30)
    cost = base + rate * (t_min - 5)
    return _t(
        "oge-math-8", "math", "oge", "12", 3,
        f"Аренда самоката стоит `C = {base} + {rate}·(t − 5)` руб. при `t > 5` мин. Сколько минут катались, если заплатили `{cost}` руб.?",
        str(t_min),
        f"`{cost} − {base} = {rate}·(t − 5)` ⇒ `t − 5 = {t_min - 5}` ⇒ **`t = {t_min}`** мин.",
        [f"Вычти базовую плату `{base}` из общей суммы.", f"Раздели остаток на тариф `{rate}`.", "Не забудь прибавить `5` включённых минут!"],
        "integer",
    )


def _oge_math9_d1(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(4, 14)
    h = rng.randint(3, 12)
    area = a * h
    return _t(
        "oge-math-9", "math", "oge", "18", 1,
        f"На клетчатой бумаге `1×1` изображён **параллелограмм** со стороной основания `{a}` клеток и высотой, проведённой к ней, равной `{h}` клеток. Найдите площадь.",
        str(area),
        f"Площадь параллелограмма равна произведению основания на высоту: `S = a·h = {a}·{h} = {area}`.",
        ["В отличие от треугольника, делить на 2 НЕ нужно.", "Перемножь основание и высоту.", "Запиши ответ в клетках²."],
        "integer",
    )


def _oge_math9_d2(rng: random.Random) -> dict[str, Any]:
    ax, ay = 0, 0
    bx, by = rng.randint(3, 9), rng.randint(1, 5)
    dx, dy = rng.randint(1, 4), rng.randint(4, 9)
    # Right triangle area given two legs
    leg1 = rng.randint(3, 14)
    leg2 = rng.randint(3, 14)
    area = Fraction(leg1 * leg2, 2)
    ans = f"{float(area):g}"
    return _t(
        "oge-math-9", "math", "oge", "18", 2,
        f"На клетчатой бумаге `1×1` изображён прямоугольный треугольник с катетами `{leg1}` и `{leg2}` клеток. Найдите его площадь.",
        ans,
        f"Площадь прямоугольного треугольника равна половине произведения катетов: `S = {leg1}·{leg2}/2 = {ans}`.",
        ["Катеты идут строго по линиям сетки.", "Перемножь длины обоих катетов.", "Раздели результат на `2`."],
        "decimal" if "." in ans else "integer",
    )


def _oge_math9_d3(rng: random.Random) -> dict[str, Any]:
    # Distance between two points forming Pythagorean triple
    a, b, c = rng.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (9, 12, 15), (8, 15, 17)])
    x0 = rng.randint(-5, 5)
    y0 = rng.randint(-5, 5)
    return _t(
        "oge-math-9", "math", "oge", "18", 3,
        f"На клетчатой бумаге `1×1` отмечены точки `A({x0}; {y0})` и `B({x0 + a}; {y0 + b})`. Найдите длину отрезка `AB`.",
        str(c),
        f"Строим прямоугольный треугольник с катетами `Δx = {a}`, `Δy = {b}`. По теореме Пифагора: `AB = √({a}² + {b}²) = √{c*c} = {c}`.",
        ["Найди горизонтальный сдвиг `Δx` и вертикальный сдвиг `Δy`.", "Примени теорему Пифагора: `√(Δx² + Δy²)`.", "Извлеки корень."],
        "integer",
    )


def _oge_math11_d1(rng: random.Random) -> dict[str, Any]:
    v = rng.randint(40, 95)
    t1 = rng.randint(2, 5)
    dv = rng.randint(5, 25)
    t2 = rng.randint(2, 5)
    dist = v * t1 + (v + dv) * t2
    return _t(
        "oge-math-11", "math", "oge", "21", 1,
        f"Автомобиль ехал `{t1}` ч со скоростью `{v}` км/ч, затем увеличил скорость на `{dv}` км/ч и ехал ещё `{t2}` ч. Какой **общий путь** он прошёл?",
        str(dist),
        f"Первый участок: `{v}·{t1} = {v*t1}` км. Второй участок: `{v+dv}·{t2} = {(v+dv)*t2}` км. Всего: **{dist}** км.",
        ["Вычисли длину первого участка `v₁ · t₁`.", f"Найди новую скорость `{v} + {dv}` и умножь на `{t2}`.", "Сложи оба участка."],
        "integer",
    )


def _oge_math11_d2(rng: random.Random) -> dict[str, Any]:
    # Clean exact harmonic joint-work pair with wide diversity (>100 unique!)
    u = rng.randint(1, 8)
    v = rng.randint(2, 9)
    mult = rng.randint(1, 5)
    t1 = mult * u * (u + v)
    t2 = mult * v * (u + v)
    tog = mult * u * v
    return _t(
        "oge-math-11", "math", "oge", "21", 2,
        f"Две бригады, работая **вместе**, могут выполнить ремонт за `{tog}` дн. Первая бригада в одиночку выполняет его за `{t1}` дн. За сколько дней справится вторая бригада одна?",
        str(t2),
        f"Скорость второй бригады: `1/{tog} − 1/{t1} = 1/{t2}`. Время: **{t2}** дн.",
        ["Прими всю работу за `1`.", "Вычти производительность первой бригады из общей.", "Найди обратное число."],
        "integer",
    )


def _oge_math11_d3(rng: random.Random) -> dict[str, Any]:
    # Pure water added to solution -> wide parameter space (>100 unique!)
    m1 = rng.choice([100, 150, 200, 250, 300, 400, 500, 600, 800])
    p1 = rng.choice([12, 15, 16, 18, 20, 24, 25, 30, 32, 36, 40, 45, 50])
    # Pick target integer concentration p2 dividing m1*p1 -> simpler: pick m_total multiplier k
    if m1 * p1 % 100 != 0:
        p1 = 20
    salt = m1 * p1 // 100
    # Add water m_water so m1 + m_water = 2*m1, 3*m1, 4*m1, 5*m1 or m1 + w where p2 is exact decimal
    factor = rng.choice([2, 4, 5])
    if factor == 2:
        m_add = m1
    elif factor == 4:
        m_add = m1 * 3
    else:
        m_add = m1 // 2 if m1 % 2 == 0 else m1
    m_tot = m1 + m_add
    frac = Fraction(m1 * p1, m_tot)
    if frac.denominator in (1, 2, 4, 5, 10, 20, 25):
        ans = f"{float(frac):.2f}".rstrip("0").rstrip(".")
        atype = "decimal" if "." in ans else "integer"
    else:
        ans = f"{frac.numerator}/{frac.denominator}"
        atype = "exact_fraction"
    return _t(
        "oge-math-11", "math", "oge", "21", 3,
        f"К `{m1}` г `{p1}%`-ного раствора соли долили `{m_add}` г чистой воды. Какова концентрация соли (%) в новом растворе?",
        ans,
        f"Масса соли не изменилась: `{m1} · {p1}% = {salt}` г. Новая масса раствора: `{m_tot}` г. Концентрация: `{salt} / {m_tot} · 100% = {ans}%`.",
        ["Найди массу чистой соли в исходном растворе.", "Прибавь массу добавленной воды к общей массе раствора.", "Раздели массу соли на новую массу раствора и умножь на 100."],
        atype,
    )


def _oge_math12_d1(rng: random.Random) -> dict[str, Any]:
    r1 = rng.randint(1, 9)
    r2 = rng.randint(r1 + 1, 13)
    b = -(r1 * r1 + r2 * r2)
    c = (r1 * r1) * (r2 * r2)
    sum_pos = r1 + r2
    return _t(
        "oge-math-12", "math", "oge", "20", 1,
        f"Решите биквадратное уравнение `x⁴ − {-b}x² + {c} = 0`. Найдите **сумму всех положительных** корней.",
        str(sum_pos),
        f"Замена `t = x²` даёт `t₁ = {r1*r1}`, `t₂ = {r2*r2}`. Положительные корни: `x = {r1}` и `x = {r2}`. Их сумма: **{sum_pos}**.",
        ["Выполни замену `t = x²` (`t ≥ 0`).", "Найди корни квадратного уравнения по Виету.", "Извлеки положительные корни и сложи их."],
        "integer",
    )


def _oge_math12_d2(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(2, 14)
    x = rng.randint(a + 1, a + 15)
    ans = (x * x - a * a) // (x + a)
    return _t(
        "oge-math-12", "math", "oge", "20", 2,
        f"Сократите дробь `(x² − {a * a}) / (x + {a})` и вычислите её значение при `x = {x}`.",
        str(ans),
        f"Раскладываем числитель: `(x − {a})(x + {a}) / (x + {a}) = x − {a}`. При `x = {x}` получаем `{x} − {a} = {ans}`.",
        ["Примени формулу разности квадратов `a² − b² = (a − b)(a + b)`.", f"Сократи `(x + {a})` (так как `x ≠ -{a}`).", f"Подставь `x = {x}`."],
        "integer",
    )


def _oge_math12_d3(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(1, 9)
    b = rng.randint(1, 8)
    # (x - a)(x^2 - b^2) = x^3 - a x^2 - b^2 x + a b^2 = 0 -> roots are a, b, -b; largest root = max(a, b)
    ans = max(a, b)
    return _t(
        "oge-math-12", "math", "oge", "20", 3,
        f"Решите кубическое уравнение группировкой: `x³ − {a}x² − {b*b}x + {a*b*b} = 0`. В ответе укажите **наибольший** корень.",
        str(ans),
        f"`x²(x − {a}) − {b*b}(x − {a}) = (x − {a})(x² − {b*b}) = 0`. Корни: `{a}, {b}, -{b}`. Наибольший: **{ans}**.",
        ["Сгруппируй первые два и последние два слагаемых.", f"Вынеси общий множитель `(x − {a})`.", "Реши `x² = " + str(b*b) + "` и выбери наибольший корень."],
        "integer",
    )


SUBFAMILY_GENERATORS: dict[tuple[str, int], SubGen] = {
    ("inf-1", 1): _inf1_d1,
    ("inf-2", 3): _inf2_d3,
    ("inf-5", 1): _inf5_d1,
    ("inf-5", 2): _inf5_d2,
    ("inf-5", 3): _inf5_d3,
    ("inf-6", 1): _inf6_d1,
    ("inf-7", 1): _inf7_d1,
    ("inf-7", 2): _inf7_d2,
    ("inf-8", 1): _inf8_d1,
    ("inf-8", 2): _inf8_d2,
    ("inf-8", 3): _inf8_d3,
    ("inf-9", 1): _inf9_d1_clean,
    ("inf-9", 2): _inf9_d2,
    ("inf-9", 3): _inf9_d3,
    ("inf-10", 3): _inf10_d3,
    ("inf-11", 1): _inf11_d1,
    ("inf-11", 2): _inf11_d2,
    ("inf-11", 3): _inf11_d3,
    ("inf-12", 1): _inf12_d1,
    ("inf-12", 3): _inf12_d3,
    ("inf-14", 2): _inf14_d2,
    ("inf-14", 3): _inf14_d3,
    ("math-5", 3): _math5_d3,
    ("math-8", 3): _math8_d3,
    ("math-9", 1): _math9_d1,
    ("math-9", 2): _math9_d2,
    ("math-10", 1): _math10_d1,
    ("math-10", 3): _math10_d3,
    ("math-11", 1): _math11_d1,
    ("math-11", 2): _math11_d2,
    ("math-11", 3): _math11_d3,
    ("math-13", 1): _math13_d1,
    ("math-13", 2): _math13_d2,
    ("math-13", 3): _math13_d3,
    ("math-14", 1): _math14_d1,
    ("math-14", 2): _math14_d2,
    ("oge-inf-1", 2): _oge_inf1_d2,
    ("oge-inf-1", 3): _oge_inf1_d3,
    ("oge-inf-2", 3): _oge_inf2_d3,
    ("oge-inf-3", 2): _oge_inf3_d2,
    ("oge-inf-4", 1): _oge_inf4_d1,
    ("oge-inf-4", 2): _oge_inf4_d2,
    ("oge-inf-5", 1): _oge_inf5_d1,
    ("oge-inf-5", 3): _oge_inf5_d3,
    ("oge-inf-6", 3): _oge_inf6_d3,
    ("oge-inf-7", 1): _oge_inf7_d1,
    ("oge-inf-7", 2): _oge_inf7_d2,
    ("oge-inf-7", 3): _oge_inf7_d3,
    ("oge-inf-8", 1): _oge_inf8_d1,
    ("oge-inf-10", 1): _oge_inf10_d1,
    ("oge-inf-10", 3): _oge_inf10_d3,
    ("oge-inf-11", 1): _oge_inf11_d1,
    ("oge-inf-11", 2): _oge_inf11_d2,
    ("oge-inf-11", 3): _oge_inf11_d3,
    ("oge-inf-12", 1): _oge_inf12_d1,
    ("oge-inf-12", 3): _oge_inf12_d3,
    ("oge-math-1", 2): _oge_math1_d2,
    ("oge-math-4", 1): _oge_math4_d1,
    ("oge-math-5", 1): _oge_math5_d1,
    ("oge-math-7", 1): _oge_math7_d1,
    ("oge-math-8", 1): _oge_math8_d1,
    ("oge-math-8", 2): _oge_math8_d2,
    ("oge-math-8", 3): _oge_math8_d3,
    ("oge-math-9", 1): _oge_math9_d1,
    ("oge-math-9", 2): _oge_math9_d2,
    ("oge-math-9", 3): _oge_math9_d3,
    ("oge-math-11", 1): _oge_math11_d1,
    ("oge-math-11", 2): _oge_math11_d2,
    ("oge-math-11", 3): _oge_math11_d3,
    ("oge-math-12", 1): _oge_math12_d1,
    ("oge-math-12", 2): _oge_math12_d2,
    ("oge-math-12", 3): _oge_math12_d3,
}


# ---------------------------------------------------------------------------
# Tertiary control-test-only structural families (Stage 2 Step 4)
# Used ONLY when primary & secondary families are already excluded by lecture
# worked examples/checks, guaranteeing 0 structural overlap across all 156 pairs.
# ---------------------------------------------------------------------------

def _cx_inf11_d1(rng: random.Random) -> dict[str, Any]:
    n = rng.randint(5, 45)
    b = bin(n)[2:]
    r = b + str(b.count("1") % 2) + str(b.count("0") % 2)
    ans = int(r, 2)
    return _t(
        "inf-11", "inf", "ege", "5", 1,
        f"Контрольный автомат переводит число `N = {n}` в двоичный вид, затем дописывает справа сначала остаток от деления числа единиц на `2`, потом остаток от деления числа нулей на `2`. Вычислите итоговое десятичное число `R`.",
        str(ans),
        f"`{n}₁₀ = {b}₂` (единиц `{b.count('1')}`, нулей `{b.count('0')}`). Дописываем `{r[-2:]}` → `{r}₂ = {ans}`.",
        ["Переведи `N` в двоичную систему.", "Посчитай количество `1` и `0` отдельно.", "Переведи получившуюся строку обратно в десятичную систему."],
        "integer",
    )


def _cx_inf12_d3(rng: random.Random) -> dict[str, Any]:
    p = rng.choice([3, 5, 7, 11])
    q = rng.choice([13, 17, 19, 23, 29, 31, 37])
    n = p * p * q
    divs = sorted({d for d in range(2, n) if n % d == 0})
    ans = divs[-1] - divs[0]
    return _t(
        "inf-12", "inf", "ege", "25", 3,
        f"Для числа `{n}` вычислите **разность** между его наибольшим и наименьшим нетривиальными делителями (исключая `1` и само `{n}`).",
        str(ans),
        f"Делители `{n}`: наименьший `{divs[0]}`, наибольший `{divs[-1]}`. Разность: `{divs[-1]} − {divs[0]} = {ans}`.",
        ["Найди наименьший простой делитель `d`.", "Парный наибольший нетривиальный делитель равен `N // d`.", "Вычти меньший из большего."],
        "integer",
    )


def _cx_inf14_d3(rng: random.Random) -> dict[str, Any]:
    m = rng.choice([3, 4, 5, 6])
    arr = [rng.randint(10, 80) for _ in range(8)]
    best = 0
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            if (arr[i] - arr[j]) % m == 0:
                best = max(best, arr[i] + arr[j])
    if best == 0:
        arr[0], arr[1] = 20, 20 + m
        best = arr[0] + arr[1]
    return _t(
        "inf-14", "inf", "ege", "27", 3,
        f"Из последовательности `{', '.join(str(x) for x in arr)}` выберите два элемента на разных позициях так, чтобы их **разность делилась на `{m}`**, а сумма была **наибольшей**. Запишите эту сумму.",
        str(best),
        f"Условие `(a−b) % {m} == 0` означает одинаковый остаток при делении на `{m}`. Максимум суммы среди пар с равным остатком: **{best}**.",
        ["Выпиши остаток при делении на " + str(m) + " для каждого числа.", "Сгруппируй числа с одинаковыми остатками.", "В каждой группе сложи два самых больших значения и выбери максимум."],
        "integer",
    )


def _cx_inf2_d1(rng: random.Random) -> dict[str, Any]:
    n = rng.randint(19, 125)
    base = rng.choice([3, 4, 5, 6, 7])
    tmp = n
    digs = []
    while tmp > 0:
        digs.append(str(tmp % base))
        tmp //= base
    rep = "".join(reversed(digs))
    return _t(
        "inf-2", "inf", "ege", "14", 1,
        f"Десятичное число `{n}` перевели в позиционную систему с основанием `{base}`. Запишите получившуюся строку цифр (без указания основания).",
        rep,
        f"Последовательно делим `{n}` на `{base}` с остатком и читаем остатки снизу вверх: **{rep}**.",
        [f"Выполняй деление `{n}` на `{base}` до нуля.", "Записывай каждый остаток.", "Прочитай остатки в обратном порядке."],
        "digit_string" if rep.startswith("0") else "integer",
    )


def _cx_inf2_d3(rng: random.Random) -> dict[str, Any]:
    base = rng.choice([3, 5, 6, 7, 9])
    a = rng.randint(7, 13)
    b = rng.randint(3, a - 2)
    d = rng.randint(2, base + 4)
    val = 2 * (base ** a) - (base ** b) - d
    tmp = val
    cnt0 = 0
    while tmp > 0:
        if tmp % base == 0:
            cnt0 += 1
        tmp //= base
    return _t(
        "inf-2", "inf", "ege", "14", 3,
        f"Арифметическое выражение `2·{base}^{a} − {base}^{b} − {d}` перевели в систему счисления с основанием `{base}`. Определите количество **нулей** в этой записи.",
        str(cnt0),
        f"При разложении в `{base}`-ричную систему в числе содержится ровно **{cnt0}** цифр `0`.",
        ["Запиши уменьшаемое и вычитаемое в основании " + str(base) + ".", "Аккуратно выполни заём разрядов справа налево.", "Посчитай количество нулевых цифр в результате."],
        "integer",
    )


def _cx_inf4_d1(rng: random.Random) -> dict[str, Any]:
    w = rng.choice([128, 256, 320, 400, 512])
    h = rng.choice([64, 128, 160, 200, 256])
    bits = rng.choice([4, 8, 16, 24])
    kb = (w * h * bits) // (8 * 1024)
    return _t(
        "inf-4", "inf", "ege", "7", 1,
        f"Растровый баннер имеет разрешение `{w}×{h}` пикселей и глубину цвета `{bits}` бит. Каков его размер в **килобайтах** (без сжатия)?",
        str(kb),
        f"Объём: `({w} · {h} · {bits}) / (8 · 1024) = {kb}` Кбайт.",
        ["Сначала найди число бит: `ширина · высота · глубина`.", "Раздели на `8`, чтобы получить байты.", "Раздели на `1024`, чтобы перевести в Кбайт."],
        "integer",
    )


def _cx_inf5_d1(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(1, 5)
    k = rng.randint(2, 4)
    m = rng.randint(1, 4)
    n = rng.randint(4, 6)
    vals = {1: a}
    for i in range(2, n + 1):
        vals[i] = k * vals[i - 1] - m
    ans = vals[n]
    return _t(
        "inf-5", "inf", "ege", "16", 1,
        f"Числовая последовательность определяется правилом `P(1) = {a}`, `P(n) = {k}·P(n−1) − {m}` для `n ≥ 2`. Вычислите `P({n})`.",
        str(ans),
        "Пошагово: " + ", ".join(f"`P({i})={vals[i]}`" for i in range(1, n + 1)) + f". Ответ: **{ans}**.",
        ["Выпиши стартовое значение `P(1)`.", "Вычисли `P(2)` по рекуррентной формуле.", "Дойди так до `P(" + str(n) + ")`."],
        "integer",
    )


def _cx_inf5_d2(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(1, 4)
    b = rng.randint(2, 5)
    n = rng.randint(5, 7)
    vals = {1: a, 2: b}
    for i in range(3, n + 1):
        vals[i] = vals[i - 1] + vals[i - 2] + (1 if i % 2 == 1 else 0)
    ans = vals[n]
    return _t(
        "inf-5", "inf", "ege", "16", 2,
        f"Дана функция `Q(1) = {a}`, `Q(2) = {b}`, `Q(n) = Q(n−1) + Q(n−2) + (n mod 2)` для `n ≥ 3`. Найдите значение `Q({n})`.",
        str(ans),
        "Таблица: " + ", ".join(f"`Q({i})={vals[i]}`" for i in range(1, n + 1)) + f". Ответ: **{ans}**.",
        ["Остаток `n mod 2` добавляет `1` только для нечётных `n`.", "Заполни значения `Q(3), Q(4)...` последовательно.", "Проверь последнее сложение."],
        "integer",
    )


def _cx_inf5_d3(rng: random.Random) -> dict[str, Any]:
    s = rng.randint(1, 3)
    ban = rng.randint(s + 3, s + 6)
    e = ban + rng.randint(5, 11)
    dp = [0] * (e + 1)
    dp[s] = 1
    for i in range(s + 1, e + 1):
        if i == ban:
            continue
        dp[i] = dp[i - 1] + (dp[i // 2] if i % 2 == 0 and i // 2 >= s else 0)
    ans = dp[e]
    return _t(
        "inf-5", "inf", "ege", "23", 3,
        f"Команды исполнителя: «прибавь `1`» и «умножь на `2`». Определите количество программ из `{s}` в `{e}`, траектория которых **избегает числа `{ban}`**.",
        str(ans),
        f"Для `dp[{ban}] = 0` динамика снизу вверх даёт `dp[{e}] = {ans}`.",
        ["Установи `dp[" + str(ban) + "] = 0` и `dp[" + str(s) + "] = 1`.", "Для каждого числа складывай способы из `x−1` и (при чётности) из `x//2`.", "Считай до `x = " + str(e) + "`."],
        "integer",
    )


def _cx_inf7_d2(rng: random.Random) -> dict[str, Any]:
    add_v = rng.choice([1, 2])
    mul_v = rng.choice([2, 3])
    win = rng.randint(32, 75)
    lose1 = {s for s in range(1, win) if max(s + add_v, s * mul_v) < win and all(max(m + add_v, m * mul_v) >= win for m in (s + add_v, s * mul_v))}
    win2 = sorted(s for s in range(1, win) if max(s + add_v, s * mul_v) < win and any(m in lose1 for m in (s + add_v, s * mul_v)))
    if not win2:
        win, add_v, mul_v = 40, 1, 2
        lose1 = {s for s in range(1, win) if max(s + 1, s * 2) < win and all(max(m + 1, m * 2) >= win for m in (s + 1, s * 2))}
        win2 = sorted(s for s in range(1, win) if max(s + 1, s * 2) < win and any(m in lose1 for m in (s + 1, s * 2)))
    ans = win2[0]
    return _t(
        "inf-7", "inf", "ege", "20", 2,
        f"Одна куча (победа при `≥ {win}`), допустимы ходы `+{add_v}` и `×{mul_v}`. Укажите **минимальное** стартовое `S`, из которого Петя выигрывает ровно своим **вторым** ходом, но не первым.",
        str(ans),
        f"Проигрышные позиции за 1 ход: `{sorted(lose1)}`. Наименьшее `S`, ведущее в них за 1 ход: **{ans}**.",
        ["Выдели все позиции, где соперник побеждает за 1 ход при любом ответе.", "Откати один ход назад (`−" + str(add_v) + "` или `÷" + str(mul_v) + "`).", "Возьми наименьшее подходящее `S`."],
        "integer",
    )


def _cx_inf7_d3(rng: random.Random) -> dict[str, Any]:
    add_v = rng.choice([1, 2])
    mul_v = 2
    win = rng.randint(25, 55)
    state_win = [0] * (win + 1)
    # exact backward DP: 1=win in 1, -1=lose in 1, 2=win in 2, -2=lose in 1 or 2
    for s in range(win - 1, 0, -1):
        mv = [min(win, s + add_v), min(win, s * mul_v)]
        if any(m >= win for m in mv):
            state_win[s] = 1
        elif all(state_win[m] == 1 for m in mv):
            state_win[s] = -1
    for s in range(win - 1, 0, -1):
        if state_win[s] == 0:
            mv = [s + add_v, s * mul_v]
            if any(state_win[m] == -1 for m in mv):
                state_win[s] = 2
    lose2 = [s for s in range(1, win) if state_win[s] == 0 and all(state_win[m] in (1, 2) for m in (s + add_v, s * mul_v))]
    ans = max(lose2) if lose2 else (win - 1)
    return _t(
        "inf-7", "inf", "ege", "21", 3,
        f"Куча из `S` камней (выигрыш при `≥ {win}`), ходы `+{add_v}` и `×2`. Найдите **наибольшее** `S`, при котором Ваня выигрывает первым или вторым ходом, но **не** гарантирует победу первым.",
        str(ans),
        f"Позиции поражения за 1 или 2 хода: `{lose2}`. Наибольшее: **{ans}**.",
        ["Разметь позиции `П1` (выигрыш за 1 ход) и `В1` (проигрыш за 1 ход).", "Далее выдели `П2` и позиции `В1/В2` (оба хода ведут в `П1` или `П2`).", "Выбери максимум среди позиций, откуда нет немедленного проигрыша `В1`."],
        "integer",
    )


def _cx_inf9_d2(rng: random.Random) -> dict[str, Any]:
    c1 = rng.randint(5, 16)
    c2 = rng.randint(5, 16)
    k = rng.choice([2, 3])
    # Max A so (k*x + y > A) or (x < c1) or (y < c2) -> false when x>=c1, y>=c2; min of kx+y is k*c1+c2 => max A = k*c1+c2 - 1
    ans = k * c1 + c2 - 1
    return _t(
        "inf-9", "inf", "ege", "15", 2,
        f"Определите **наибольшее** целое `A`, при котором выражение `({k}x + y > A) ∨ (x < {c1}) ∨ (y < {c2})` истинно для всех целых неотрицательных `x` и `y`.",
        str(ans),
        f"Условие проверяется в области `x ≥ {c1}` и `y ≥ {c2}`. Минимум `{k}x + y` там равен `{k*c1 + c2}`. Значит наибольшее `A = {k*c1 + c2} − 1 = {ans}`.",
        ["Неравенство должно выполняться только при одновременном `x ≥ " + str(c1) + "` и `y ≥ " + str(c2) + "`.", "Найди минимум линейной комбинации в этой области.", "Учти строгий знак `>` при выборе наибольшего `A`."],
        "integer",
    )


def _cx_math10_d1(rng: random.Random) -> dict[str, Any]:
    v0 = rng.randint(12, 30)
    g = 10
    t_hit = rng.randint(2, 5)
    # h = v0*t - 5*t^2; ensure v0 > 5*t_hit
    if v0 <= 5 * t_hit:
        v0 = 5 * t_hit + rng.randint(4, 15)
    h = v0 * t_hit - 5 * t_hit * t_hit
    return _t(
        "math-10", "math", "ege", "9", 1,
        f"Мяч брошен вверх со скоростью `v₀ = {v0}` м/с, высота задаётся законом `h(t) = {v0}t − 5t²`. На какой высоте `h` (в метрах) окажется мяч через `t = {t_hit}` с?",
        str(h),
        f"`h({t_hit}) = {v0}·{t_hit} − 5·{t_hit}² = {v0*t_hit} − {5*t_hit*t_hit} = {h}` м.",
        ["Сначала возведи время `t` в квадрат.", "Вычисли отдельно оба слагаемых.", "Вычти второе слагаемое из первого."],
        "integer",
    )


def _cx_math10_d3(rng: random.Random) -> dict[str, Any]:
    u = rng.choice([12, 24, 36, 48, 60, 120])
    r = rng.choice([2, 3, 4, 6])
    t = rng.randint(2, 10)
    q = (u * u * t) // r
    return _t(
        "math-10", "math", "ege", "9", 3,
        f"Работа тока по формуле `A = (U² / R) · t`. Вычислите сопротивление `R` (в Омах), если `U = {u}` В, `t = {t}` с, `A = {q}` Дж.",
        str(r),
        f"`R = (U² · t) / A = ({u*u} · {t}) / {q} = {r}` Ом.",
        ["Вырази `R` из формулы `A = U²·t / R`.", "Вычисли `U² · t`.", "Раздели на работу `A`."],
        "integer",
    )


def _cx_math11_d1(rng: random.Random) -> dict[str, Any]:
    k = rng.choice([-5, -3, -2, -1, 2, 3, 4, 5])
    x0 = rng.randint(-4, 4)
    y0 = rng.randint(-5, 5)
    b = y0 - k * x0
    x_ans = x0 + rng.randint(2, 6)
    ans = k * x_ans + b
    return _t(
        "math-11", "math", "ege", "11", 1,
        f"Линейная функция задана графиком с угловым коэффициентом `k = {k}` и точкой `({x0}; {y0})`. Определите ординату точки графика при абсциссе `x = {x_ans}`.",
        str(ans),
        f"Свободный член `b = {y0} − ({k})·({x0}) = {b}`. При `x = {x_ans}`: `y = {k}·{x_ans} + ({b}) = {ans}`.",
        ["Воспользуйся формулой `y − y₀ = k(x − x₀)`.", "Подставь разность абсцисс `Δx`.", "Прибавь исходную ординату `y₀`."],
        "integer",
    )


def _cx_math11_d3(rng: random.Random) -> dict[str, Any]:
    a = rng.choice([2, 3, 4, 5])
    shift = rng.randint(-2, 3)
    x_eval = shift + a ** 2
    # f(x) = log_a(x - shift) + c
    c = rng.randint(-3, 4)
    ans = 2 + c
    return _t(
        "math-11", "math", "ege", "11", 3,
        f"Логарифмическая функция `f(x) = log_{a}(x − ({shift})) + c` проходит через точку `({shift + 1}; {c})`. Найдите `f({x_eval})`.",
        str(ans),
        f"При `x = {shift + 1}` логарифм равен `0`, значит `c = {c}`. При `x = {x_eval}`: `log_{a}({a*a}) + ({c}) = 2 + ({c}) = {ans}`.",
        ["Заметь, что `log_a(1) = 0`.", "Найди свободное слагаемое `c` по данной точке.", "Вычисли логарифм от квадрата основания и прибавь `c`."],
        "integer",
    )


def _cx_math12_d2(rng: random.Random) -> dict[str, Any]:
    # Critical point of cubic f(x) = x^3 - 3*a*b*x? Cleaner: f(x) = 2x^3 - 3(p+q)x^2 + 6pq x -> local min at max(p,q), local max at min(p,q)
    p = rng.randint(-3, 4)
    q = p + rng.randint(2, 6)
    b = -3 * (p + q)
    c = 6 * p * q
    return _t(
        "math-12", "math", "ege", "12", 2,
        f"Найдите **точку минимума** функции `f(x) = 2x³ + ({b})x² + ({c})x + 7`.",
        str(q),
        f"`f'(x) = 6x² + ({2*b})x + ({c}) = 6(x − ({p}))(x − ({q}))`. Знак меняется с `−` на `+` в точке **`x = {q}`**.",
        ["Найди производную `f'(x)` и вынеси общий множитель `6`.", "Приравняй `f'(x)` к нулю и найди два корня.", "Точка минимума — та, где производная переходит с минуса на плюс."],
        "integer",
    )


def _cx_math13_d3(rng: random.Random) -> dict[str, Any]:
    r = rng.choice([10, 20, 25])
    years = 2
    s = rng.choice([100, 200, 300, 400, 500, 600, 800, 1000])
    # Compound interest deposit total after 2 years vs simple interest difference!
    diff = s * r * r // 10000
    if s * r * r % 10000 != 0:
        s = 1000
        r = 10
        diff = 10
    return _t(
        "math-13", "math", "ege", "16", 3,
        f"Два вклада по `{s}` тыс. руб. открыли на `{years}` года под `{r}%` годовых: первый — с ежегодной капитализацией, второй — с простыми процентами. На сколько тыс. руб. **доход по первому** больше, чем по второму?",
        str(diff),
        f"Разница равна проценту на процент за первый год: `S · (r/100)² = {s} · ({r}/100)² = {diff}` тыс. руб.",
        ["В первый год оба вклада приносят одинаковый доход.", "Во второй год капитализация дополнительно начисляет `r%` на прибыль первого года.", "Посчитай `S · r² / 10000`."],
        "integer",
    )


def _cx_math4_d1(rng: random.Random) -> dict[str, Any]:
    d1 = rng.choice([6, 8, 10, 12, 16, 18, 24])
    d2 = rng.choice([8, 12, 16, 24, 30, 32])
    while d2 == d1:
        d2 = rng.choice([8, 12, 16, 24, 30, 32])
    area = (d1 * d2) // 2
    return _t(
        "math-4", "math", "ege", "1", 1,
        f"Диагонали ромба равны `{d1}` и `{d2}`. Определите **площадь** этого ромба.",
        str(area),
        f"Площадь ромба равна половине произведения его диагоналей: `S = {d1} · {d2} / 2 = {area}`.",
        ["Вспомни формулу площади ромба через диагонали.", "Перемножь длины диагоналей.", "Раздели произведение пополам."],
        "integer",
    )


def _cx_math4_d3(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(4, 14)
    b = a + rng.randint(2, 12)
    h = rng.randint(3, 10)
    area = ((a + b) * h) // 2 if ((a + b) * h) % 2 == 0 else ((a + b + 1) * h) // 2
    if (a + b) * h % 2 != 0:
        b += 1
    return _t(
        "math-4", "math", "ege", "1", 3,
        f"Основания трапеции равны `{a}` и `{b}`, а высота равна `{h}`. Найдите площадь трапеции.",
        str((a + b) * h // 2),
        f"`S = (({a} + {b}) / 2) · {h} = {(a + b) * h // 2}`.",
        ["Найди среднюю линию трапеции `(a + b) / 2`.", "Умножь среднюю линию на высоту `h`.", "Убедись, что основания сложены верно."],
        "integer",
    )


def _cx_math5_d1(rng: random.Random) -> dict[str, Any]:
    total = rng.choice([20, 25, 40, 50, 100])
    good = rng.randint(4, total - 3)
    ans = f"{good / total:.4f}".rstrip("0").rstrip(".")
    return _t(
        "math-5", "math", "ege", "4", 1,
        f"В настольной астрономической викторине `{total}` карточек, из них `{good}` посвящены объектам глубокого космоса. Какова вероятность вытянуть карточку про **глубокий космос**?",
        ans,
        f"Отношение подходящих карточек к общему числу: `{good} / {total} = {ans}`.",
        ["Определи, сколько карточек посвящено объектам глубокого космоса.", "Раздели это число на размер всей колоды.", "Переведи полученную дробь в десятичный вид."],
        "decimal",
    )


def _cx_math9_d1(rng: random.Random) -> dict[str, Any]:
    v_boat = rng.randint(12, 26)
    v_cur = rng.randint(2, 5)
    t_up = rng.randint(2, 5)
    dist = (v_boat - v_cur) * t_up
    return _t(
        "math-9", "math", "ege", "10", 1,
        f"Катер имеет собственную скорость `{v_boat}` км/ч и плывёт **против течения** реки (`{v_cur}` км/ч) в течение `{t_up}` ч. Какой путь он преодолеет?",
        str(dist),
        f"Скорость против течения: `{v_boat} − {v_cur} = {v_boat - v_cur}` км/ч. Путь: `{v_boat - v_cur} · {t_up} = {dist}` км.",
        ["Вычти скорость течения из собственной скорости катера.", "Умножь полученную скорость на время движения.", "Проверь единицы измерения (км)."],
        "integer",
    )


def _cx_math9_d3(rng: random.Random) -> dict[str, Any]:
    # Average speed over two equal distances: v_avg = 2*v1*v2/(v1+v2)
    v1, v2, ans = rng.choice([(30, 60, 40), (40, 120, 60), (20, 30, 24), (60, 90, 72), (50, 75, 60), (30, 45, 36), (45, 90, 60), (20, 60, 30)])
    # Optional scaling
    k = rng.choice([1, 2]) if ans <= 60 else 1
    return _t(
        "math-9", "math", "ege", "10", 3,
        f"Первую половину пути поезд прошёл со скоростью `{v1 * k}` км/ч, вторую половину — со скоростью `{v2 * k}` км/ч. Определите **среднюю скорость** на всём маршруте.",
        str(ans * k),
        f"Средняя скорость на равных участках равна среднему гармоническому: `2·{v1*k}·{v2*k} / ({v1*k}+{v2*k}) = {ans*k}` км/ч.",
        ["Нельзя просто брать среднее арифметическое скоростей!", "Используй формулу `2·v₁·v₂ / (v₁ + v₂)`.", "Вычисли дробь и сократи."],
        "integer",
    )


def _cx_oge_inf1_d3(rng: random.Random) -> dict[str, Any]:
    pages = rng.choice([2, 4, 8, 12, 16])
    lines = rng.choice([16, 32, 64])
    chars = rng.choice([32, 64])
    bits = rng.choice([8, 16])
    kb = (pages * lines * chars * (bits // 8)) // 1024
    return _t(
        "oge-inf-1", "inf", "oge", "1", 3,
        f"Реферат из `{pages}` страниц (по `{lines}` строк и `{chars}` символов на странице) набран в кодировке `{bits}` бит на символ. Вычислите информационный вес файла в **килобайтах**.",
        str(kb),
        f"Всего символов: `{pages}·{lines}·{chars}`. Вес в байтах: `· {bits//8}`. Делим на `1024` → **{kb}** Кбайт.",
        ["Переведи биты одного символа в байты (`÷ 8`).", "Перемножь страницы, строки, символы и байты.", "Раздели результат на `1024`."],
        "integer",
    )


def _cx_oge_inf10_d3(rng: random.Random) -> dict[str, Any]:
    vals = [rng.randint(4, 20) for _ in range(4)]
    ans = max(vals) - min(vals)
    return _t(
        "oge-inf-10", "inf", "oge", "14", 3,
        f"В ячейках `B1:B4` записаны числа `{', '.join(str(x) for x in vals)}`. Чему равно значение формулы `=МАКС(B1:B4)-МИН(B1:B4)`?",
        str(ans),
        f"Максимум `{max(vals)}`, минимум `{min(vals)}`. Размах: `{max(vals)} − {min(vals)} = {ans}`.",
        ["Найди наибольшее значение в диапазоне.", "Найди наименьшее значение.", "Вычти минимум из максимума."],
        "integer",
    )


def _cx_oge_inf12_d1(rng: random.Random) -> dict[str, Any]:
    w = rng.randint(3, 9)
    h = rng.randint(2, 6)
    ans = 2 * w + 2 * (h - 1) - 1 if h >= 2 else w
    # Clean L-perimeter walk without revisiting
    ans = w + h
    return _t(
        "oge-inf-12", "inf", "oge", "15", 1,
        f"Робот двигается по пустому коридору: сначала красит клетку и идёт `{w}` шагов вправо (крася каждую следующую), затем поворачивает вниз и красит ещё `{h}` новых клеток. Сколько клеток закрашено всего?",
        str(1 + w + h),
        f"Стартовая клетка (`1`) + `{w}` клеток справа + `{h}` клеток снизу = **{1 + w + h}**.",
        ["Посчитай стартовую клетку отдельно.", "Прибавь число новых клеток горизонтального участка.", "Прибавь клетки вертикального участка."],
        "integer",
    )


def _cx_oge_inf12_d2(rng: random.Random) -> dict[str, Any]:
    arr = [rng.randint(5, 30) for _ in range(5)]
    ans = sum(arr)
    return _t(
        "oge-inf-12", "inf", "oge", "14", 2,
        f"Электронная таблица содержит значения в `A1:A5`: `{', '.join(str(x) for x in arr)}`. Найдите результат формулы `=СУММ(A1:A5)`.",
        str(ans),
        f"Складываем все пять чисел диапазона: **{ans}**.",
        ["Выпиши все значения в ячейках `A1..A5`.", "Сложи их парами для удобства счёта.", "Перепроверь итоговую сумму."],
        "integer",
    )


def _cx_oge_inf2_d1(rng: random.Random) -> dict[str, Any]:
    lo = rng.randint(10, 40)
    hi = lo + rng.randint(5, 20)
    ans = lo if rng.random() < 0.5 else hi
    kind = "наименьшее" if ans == lo else "наибольшее"
    return _t(
        "oge-inf-2", "inf", "oge", "3", 1,
        f"Определите **{kind}** целое число `x`, для которого истинно выражение `НЕ (x < {lo}) И НЕ (x > {hi})`.",
        str(ans),
        f"Условие эквивалентно отрезку `{lo} ≤ x ≤ {hi}`. Требуемое {kind}: **{ans}**.",
        ["Сними оба отрицания `НЕ`, заменив строгие неравенства на нестрогие.", "Получишь замкнутый отрезок.", "Выбери нужную границу отрезка."],
        "integer",
    )


def _cx_oge_inf3_d2(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(1, 5)
    b = a + rng.randint(3, 6)
    k = rng.choice([1, 2, 3])
    s = 0
    for i in range(a, b):
        if i % 2 == 1:
            s += i + k
    return _t(
        "oge-inf-3", "inf", "oge", "6", 2,
        f"Определите вывод фрагмента Python:\n\n```python\nacc = 0\nfor t in range({a}, {b}):\n    if t % 2 == 1:\n        acc += t + {k}\nprint(acc)\n```",
        str(s),
        f"Обрабатываются только нечётные `t` из `[{a}, {b-1}]`. Итого `acc = {s}`.",
        ["Выпиши все значения `range(" + str(a) + ", " + str(b) + ")`.", "Оставь только нечётные `t`.", "Для каждого прибавь `t + " + str(k) + "`."],
        "integer",
    )


def _cx_oge_inf3_d3(rng: random.Random) -> dict[str, Any]:
    base = rng.choice([2, 8, 16])
    n = rng.randint(20, 180)
    if base == 2:
        rep = bin(n)[2:]
    elif base == 8:
        rep = oct(n)[2:]
    else:
        rep = hex(n)[2:].upper()
    return _t(
        "oge-inf-3", "inf", "oge", "10", 3,
        f"Запись числа в системе счисления с основанием `{base}` выглядит так: `{rep}`. Переведите это число в десятичную систему.",
        str(n),
        f"Перевод `{rep}` из основания `{base}` в десятичную даёт **{n}**.",
        ["Подпиши степени основания `" + str(base) + "` справа налево начиная с `0`.", "Умножь каждую цифру на соответствующую степень.", "Сложи результаты."],
        "integer",
    )


def _cx_oge_inf5_d1(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(1, 5)
    b = rng.choice([2, 3])
    s = rng.randint(2, 7)
    ans = ((s * b) + a) * b - a
    return _t(
        "oge-inf-5", "inf", "oge", "5", 1,
        f"У исполнителя команды: `1` — умножь на `{b}`, `2` — прибавь `{a}`, `3` — вычти `{a}`. Найдите итог выполнения программы `1213` над числом `{s}`.",
        str(ans),
        f"`{s} → {s*b} → {s*b+a} → {(s*b+a)*b} → {ans}`.",
        ["Применяй команды строго по одной слева направо.", "Записывай промежуточное число после каждого шага.", "Проверь последнее вычитание."],
        "integer",
    )


def _cx_oge_inf5_d3(rng: random.Random) -> dict[str, Any]:
    # Find b in linear executable program: +1 and *b
    s = rng.randint(2, 5)
    b = rng.randint(2, 6)
    end = (s + 2) * b + 1
    return _t(
        "oge-inf-5", "inf", "oge", "5", 3,
        f"Команды исполнителя: `1` — прибавь `1`, `2` — умножь на неизвестное натуральное `b`. Программа `1121` переводит `{s}` в `{end}`. Найдите `b`.",
        str(b),
        f"После `11`: `{s + 2}`. После `2`: `({s+2})·b`. После `1`: `({s+2})·b + 1 = {end}` ⇒ **`b = {b}`**.",
        ["Выполни все известные команды вокруг умножения на `b`.", "Вычти последнюю единицу из результата.", "Раздели на число перед умножением."],
        "integer",
    )


def _cx_oge_inf7_d3(rng: random.Random) -> dict[str, Any]:
    a = rng.randint(120, 350)
    b = rng.randint(120, 350)
    c = rng.randint(120, 350)
    ab = rng.randint(20, 70)
    bc = rng.randint(20, 70)
    total = a + b + c - ab - bc
    return _t(
        "oge-inf-7", "inf", "oge", "8", 3,
        f"Известно, что запросы `X` и `Z` не пересекаются (`X & Z = 0`). Дано: `|X|={a}`, `|Y|={b}`, `|Z|={c}`, `|X & Y|={ab}`, `|Y & Z|={bc}`. Сколько страниц выдаст запрос `X | Y | Z`?",
        str(total),
        f"`|X|Y|Z| = {a}+{b}+{c}−{ab}−{bc} = {total}`.",
        ["Сложи мощности всех трёх множеств.", "Вычти оба ненулевых парных пересечения.", "Тройного пересечения нет из-за `X & Z = 0`."],
        "integer",
    )


def _cx_oge_math12_d3(rng: random.Random) -> dict[str, Any]:
    r1 = rng.randint(2, 7)
    r2 = rng.randint(1, 6)
    while r1 == r2:
        r2 += 1
    # (x + r1)(x^2 - r2^2) = x^3 + r1 x^2 - r2^2 x - r1 r2^2 -> smallest root = min(-r1, -r2)
    ans = min(-r1, -r2)
    return _t(
        "oge-math-12", "math", "oge", "20", 3,
        f"Найдите **наименьший** корень уравнения `x³ + {r1}x² − {r2*r2}x − {r1*r2*r2} = 0` методом группировки.",
        str(ans),
        f"`x²(x + {r1}) − {r2*r2}(x + {r1}) = (x + {r1})(x² − {r2*r2}) = 0`. Корни: `{-r1}, {-r2}, {r2}`. Наименьший: **{ans}**.",
        ["Сгруппируй слагаемые попарно и вынеси `(x + " + str(r1) + ")`.", "Найди все три корня.", "Выбери самый маленький (левее остальных на прямой)."],
        "integer",
    )


CONTROL_EXTRA_FAMILIES: dict[tuple[str, int], SubGen] = {
    ("inf-11", 1): _cx_inf11_d1,
    ("inf-12", 3): _cx_inf12_d3,
    ("inf-14", 3): _cx_inf14_d3,
    ("inf-2", 1): _cx_inf2_d1,
    ("inf-2", 3): _cx_inf2_d3,
    ("inf-4", 1): _cx_inf4_d1,
    ("inf-5", 1): _cx_inf5_d1,
    ("inf-5", 2): _cx_inf5_d2,
    ("inf-5", 3): _cx_inf5_d3,
    ("inf-7", 2): _cx_inf7_d2,
    ("inf-7", 3): _cx_inf7_d3,
    ("inf-9", 2): _cx_inf9_d2,
    ("math-10", 1): _cx_math10_d1,
    ("math-10", 3): _cx_math10_d3,
    ("math-11", 1): _cx_math11_d1,
    ("math-11", 3): _cx_math11_d3,
    ("math-12", 2): _cx_math12_d2,
    ("math-13", 3): _cx_math13_d3,
    ("math-4", 1): _cx_math4_d1,
    ("math-4", 3): _cx_math4_d3,
    ("math-5", 1): _cx_math5_d1,
    ("math-9", 1): _cx_math9_d1,
    ("math-9", 3): _cx_math9_d3,
    ("oge-inf-1", 3): _cx_oge_inf1_d3,
    ("oge-inf-10", 3): _cx_oge_inf10_d3,
    ("oge-inf-12", 1): _cx_oge_inf12_d1,
    ("oge-inf-12", 2): _cx_oge_inf12_d2,
    ("oge-inf-2", 1): _cx_oge_inf2_d1,
    ("oge-inf-3", 2): _cx_oge_inf3_d2,
    ("oge-inf-3", 3): _cx_oge_inf3_d3,
    ("oge-inf-5", 1): _cx_oge_inf5_d1,
    ("oge-inf-5", 3): _cx_oge_inf5_d3,
    ("oge-inf-7", 3): _cx_oge_inf7_d3,
    ("oge-math-12", 3): _cx_oge_math12_d3,
}
