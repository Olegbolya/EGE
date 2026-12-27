from __future__ import annotations

import heapq
import math
import random
from fractions import Fraction
from functools import lru_cache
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


def _dijkstra(n: int, edges: list[tuple[int, int, int]], start: int, end: int) -> int:
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    dist = [10**9] * n
    dist[start] = 0
    pq: list[tuple[int, int]] = [(0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist[end]


def _dag_count_paths(
    nodes: list[str],
    edges: dict[str, list[str]],
    start: str,
    end: str,
    must: str | None = None,
    avoid: str | None = None,
) -> int:
    memo: dict[str, int] = {}

    def dfs(u: str) -> int:
        if u == avoid:
            return 0
        if u == end:
            return 1
        if u in memo:
            return memo[u]
        total = 0
        for v in edges.get(u, []):
            total += dfs(v)
        memo[u] = total
        return total

    if must is None:
        return dfs(start)
    # Count paths start -> must -> end avoiding `avoid`
    def dfs_to(u: str, target: str, m: dict[str, int]) -> int:
        if u == avoid:
            return 0
        if u == target:
            return 1
        if u in m:
            return m[u]
        s = 0
        for v in edges.get(u, []):
            s += dfs_to(v, target, m)
        m[u] = s
        return s

    return dfs_to(start, must, {}) * dfs_to(must, end, {})


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-6 (Стереометрия: объёмы и площади поверхностей, КИМ 3)
# ---------------------------------------------------------------------------

def _gen_math6(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        mode = rng.choice(["cube_surface", "box_volume", "prism_volume"])
        if mode == "cube_surface":
            a = rng.randint(2, 12)
            ans = 6 * a * a
            statement = f"Ребро куба равно `{a}`. Найдите площадь поверхности куба."
            hints = [
                "Сколько одинаковых квадратных граней у куба?",
                f"Площадь одной грани со стороной `{a}` равна `a²`.",
                f"Умножь площадь одной грани (`{a * a}`) на количество граней (`6`).",
            ]
            solution = f"У куба `6` равных граней. `S = 6a² = 6 · {a}² = 6 · {a * a} = {ans}`.\nОтвет: **{ans}**."
        elif mode == "box_volume":
            a = rng.randint(2, 10)
            b = rng.randint(2, 10)
            c = rng.randint(2, 9)
            while a == b == c:
                c = rng.randint(2, 9)
            ans = a * b * c
            statement = f"Измерения прямоугольного параллелепипеда равны `{a}`, `{b}` и `{c}`. Найдите его объём."
            hints = [
                "Вспомни формулу объёма прямоугольного параллелепипеда через три измерения.",
                "Перемножь длину, ширину и высоту — они все даны в условии.",
                f"Посчитай `{a} · {b} · {c}` аккуратно по шагам.",
            ]
            solution = f"`V = a · b · c = {a} · {b} · {c} = {ans}`.\nОтвет: **{ans}**."
        else:
            s_base = rng.randint(5, 28)
            h = rng.randint(3, 14)
            ans = s_base * h
            statement = f"Площадь основания прямой призмы равна `{s_base}`, а высота равна `{h}`. Найдите объём призмы."
            hints = [
                "Для любой призмы объём считается одинаково через площадь основания и высоту.",
                "Нужно ли делить на `3`, как в пирамиде? Нет — у призмы стенки не сходятся в точку.",
                f"Вычисли `V = S_осн · h = {s_base} · {h}`.",
            ]
            solution = f"`V = S_осн · h = {s_base} · {h} = {ans}`.\nОтвет: **{ans}**."
        return _task("math-6", "math", "ege", "3", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        mode = rng.choice(["pyramid_vol", "cube_scale", "cyl_cone_ratio"])
        if mode == "pyramid_vol":
            a = rng.randint(3, 12)
            h = rng.choice([3, 6, 9, 12, 15])
            ans = (a * a * h) // 3
            statement = f"В правильной четырёхугольной пирамиде сторона основания равна `{a}`, а высота равна `{h}`. Найдите объём пирамиды."
            hints = [
                "Какая фигура лежит в основании правильной четырёхугольной пирамиды?",
                f"Площадь квадрата со стороной `{a}` равна `{a * a}`. Вспомни коэффициент для объёма пирамиды.",
                f"Вычисли `V = (1/3) · S_осн · h = ({a * a} · {h}) / 3`.",
            ]
            solution = (
                f"Основание — квадрат: `S_осн = {a}² = {a * a}`.\n"
                f"Объём пирамиды: `V = (1/3) · {a * a} · {h} = {ans}`.\nОтвет: **{ans}**."
            )
        elif mode == "cube_scale":
            k = rng.randint(2, 6)
            ask_area = rng.choice([True, False])
            if ask_area:
                ans = k * k
                statement = f"Ребро куба увеличили в `{k}` раз(а). Во сколько раз увеличилась площадь его поверхности?"
                hints = [
                    "Площадь зависит от квадрата линейного размера.",
                    "Подставь вместо `a` новое ребро `k · a` в формулу `S = 6a²`.",
                    f"Найди отношение `S₂ / S₁ = ({k}a)² / a²`.",
                ]
                solution = f"При увеличении ребра в `{k}` раз площадь поверхности растёт в `k² = {k}² = {ans}` раз.\nОтвет: **{ans}**."
            else:
                ans = k ** 3
                statement = f"Ребро куба увеличили в `{k}` раз(а). Во сколько раз увеличился его объём?"
                hints = [
                    "Объём — трёхмерная величина: меняется длина, ширина и высота одновременно.",
                    "Сравни `V₂ = (k·a)³` и `V₁ = a³`.",
                    f"Вычисли `{k}³`.",
                ]
                solution = f"При масштабировании линейных размеров в `{k}` раз объём увеличивается в `k³ = {k}³ = {ans}` раз.\nОтвет: **{ans}**."
        else:
            v_cone = rng.randint(7, 45)
            ans = 3 * v_cone
            statement = (
                f"Цилиндр и конус имеют общее основание и общую высоту. "
                f"Объём конуса равен `{v_cone}`. Найдите объём цилиндра."
            )
            hints = [
                "Сравни формулы объёма цилиндра и конуса с одинаковыми `S_осн` и `h`.",
                "Конус «вмещается» в цилиндр ровно целое число раз — сколько?",
                f"Умножь `{v_cone}` на `3`.",
            ]
            solution = f"`V_цил = S·h`, а `V_кон = (1/3)·S·h`, значит `V_цил = 3 · {v_cone} = {ans}`.\nОтвет: **{ans}**."
        return _task("math-6", "math", "ege", "3", 2, statement, str(ans), solution, hints)

    # difficulty 3: scaling cylinder/cone or sphere surface/volume ratio
    mode = rng.choice(["cyl_scale", "sphere_scale", "liquid_level"])
    if mode == "cyl_scale":
        r_mult = rng.randint(2, 5)
        h_div = rng.choice([2, 3, 4])
        base_v = h_div * rng.randint(3, 18)
        ans = (base_v * r_mult * r_mult) // h_div
        statement = (
            f"Объём цилиндра равен `{base_v}`. Радиус основания увеличили в `{r_mult}` раз(а), "
            f"а высоту уменьшили в `{h_div}` раз(а). Найдите объём нового цилиндра."
        )
        hints = [
            "Вспомни формулу `V = πr²h`: в какой степени входит `r`, а в какой `h`?",
            f"Если `r → {r_mult}r`, то `r²` умножается на `{r_mult * r_mult}`. Высота делится на `{h_div}`.",
            f"Вычисли `{base_v} · {r_mult * r_mult} / {h_div}`.",
        ]
        solution = (
            f"`V₂ = π({r_mult}r)² · (h / {h_div}) = ({r_mult * r_mult}/{h_div}) · πr²h = "
            f"({r_mult * r_mult}/{h_div}) · {base_v} = {ans}`.\nОтвет: **{ans}**."
        )
    elif mode == "sphere_scale":
        r1 = rng.randint(1, 5)
        k = rng.randint(2, 5)
        r2 = r1 * k
        ans = k ** 3
        statement = f"Даны два шара радиусов `{r1}` и `{r2}`. Во сколько раз объём второго шара больше объёма первого?"
        hints = [
            "Нужно ли считать само значение `π` или оно сократится в отношении?",
            "Отношение объёмов подобных тел равно кубу отношения их радиусов `(R₂ / R₁)³`.",
            f"Найди `k = {r2} / {r1}` и возведи в куб.",
        ]
        solution = f"Все шары подобны. `V₂ / V₁ = ({r2}/{r1})³ = {k}³ = {ans}`.\nОтвет: **{ans}**."
    else:
        k = rng.randint(2, 5)
        h1 = k * k * rng.randint(2, 6)
        ans = h1 // (k * k)
        statement = (
            f"В цилиндрический сосуд налили жидкость до уровня `{h1}` см. "
            f"На какой высоте (в см) окажется уровень этой же жидкости, если перелить её в цилиндр с радиусом основания в `{k}` раз больше?"
        )
        hints = [
            "Объём жидкости при переливании не меняется: `πr₁²h₁ = πr₂²h₂`.",
            f"Если радиус больше в `{k}` раз, то площадь основания больше в `{k * k}` раз.",
            f"Значит высота уменьшится во столько же раз: `{h1} / {k * k}`.",
        ]
        solution = (
            f"Объём сохраняется: `r₁²h₁ = ({k}r₁)²h₂`, откуда `h₂ = h₁ / {k * k} = {h1} / {k * k} = {ans}` см.\n"
            f"Ответ: **{ans}**."
        )
    return _task("math-6", "math", "ege", "3", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-7 (Тригонометрия, КИМ 6, 7)
# ---------------------------------------------------------------------------

def _gen_math7(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        mode = rng.choice(["double_sin", "pyth_id", "cos_double"])
        if mode == "double_sin":
            k = rng.choice([4, 6, 8, 10, 12, 16, 20, 24])
            # k * sin(15) * cos(15) = k/2 * sin(30) = k/4
            ans_f = Fraction(k, 4)
            statement = f"Найдите значение выражения `{k} · sin(15°) · cos(15°)`."
            hints = [
                "Вспомни формулу синуса двойного угла: `sin(2α) = 2 · sin(α) · cos(α)`.",
                f"Выдели `2 · sin(15°) · cos(15°)` — останется множитель `{k // 2}`.",
                f"Подставь `sin(30°) = 0.5` и умножь на `{k // 2}`.",
            ]
            solution = (
                f"`{k} · sin(15°) · cos(15°) = {k // 2} · (2 sin(15°) cos(15°)) = "
                f"{k // 2} · sin(30°) = {k // 2} · 0.5 = {_fmt_num(ans_f)}`.\nОтвет: **{_fmt_num(ans_f)}**."
            )
            ans = _fmt_num(ans_f)
        elif mode == "pyth_id":
            a = rng.randint(3, 19)
            ang = rng.choice([17, 23, 31, 38, 42, 55, 64, 71])
            b = rng.randint(-12, 12)
            ans_val = a + b
            b_str = f" + {b}" if b > 0 else (f" − {abs(b)}" if b < 0 else "")
            statement = f"Найдите значение выражения `{a}sin²({ang}°) + {a}cos²({ang}°){b_str}`."
            hints = [
                "Вынеси общий множитель перед `sin²` и `cos²` за скобки.",
                "Чему равна сумма `sin²(α) + cos²(α)` для любого угла `α`?",
                f"Замени скобку на `1` и посчитай `{a}{b_str}`.",
            ]
            solution = (
                f"`{a}(sin²({ang}°) + cos²({ang}°)){b_str} = {a} · 1{b_str} = {ans_val}`.\n"
                f"Ответ: **{ans_val}**."
            )
            ans = str(ans_val)
        else:
            k = rng.choice([2, 4, 6, 8, 10, 14, 18, 22])
            # k * (cos^2(30) - sin^2(30)) = k * cos(60) = k/2
            ans = str(k // 2)
            statement = f"Найдите значение выражения `{k} · (cos²(30°) − sin²(30°))`."
            hints = [
                "В скобках записана правая часть формулы косинуса двойного угла.",
                "`cos²(α) − sin²(α) = cos(2α)`. Чему равен `cos(60°)`?",
                f"Умножь `{k}` на `0.5`.",
            ]
            solution = f"`{k} · cos(60°) = {k} · 0.5 = {ans}`.\nОтвет: **{ans}**."
        return _task("math-7", "math", "ege", "7", 1, statement, ans, solution, hints)

    if difficulty == 2:
        mode = rng.choice(["find_cos", "double_from_sin"])
        if mode == "find_cos":
            sin_num, cos_num, den = rng.choice([(3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (8, 15, 17)])
            # Pick denominator 5 or 10 or use exact fraction decimal for 5
            if den != 5:
                sin_num, cos_num, den = rng.choice([(3, 4, 5), (4, 3, 5)])
            quad = rng.choice(["II", "III", "IV"])
            if quad == "II":
                s_sign, c_sign, q_txt = "", "-", "π/2 < α < π"
            elif quad == "III":
                s_sign, c_sign, q_txt = "-", "-", "π < α < 3π/2"
            else:
                s_sign, c_sign, q_txt = "-", "", "3π/2 < α < 2π"
            sin_val = f"{s_sign}{_fmt_num(Fraction(sin_num, den))}"
            cos_val_f = Fraction(-cos_num if c_sign == "-" else cos_num, den)
            ans = _fmt_num(cos_val_f)
            statement = f"Найдите `cos(α)`, если `sin(α) = {sin_val}` и `{q_txt}`."
            hints = [
                "Используй основное тригонометрическое тождество `sin²(α) + cos²(α) = 1`.",
                f"Сначала найди `cos²(α) = 1 − ({sin_val})² = {cos_num * cos_num}/{den * den}`.",
                f"Обязательно проверь знак `cos(α)` в четверти `{q_txt}` на единичной окружности!",
            ]
            solution = (
                f"`cos²(α) = 1 − ({sin_val})² = {cos_num * cos_num}/{den * den}`, значит `|cos(α)| = {cos_num}/{den}`.\n"
                f"В четверти `{q_txt}` косинус `{'отрицательный' if c_sign == '-' else 'положительный'}`, "
                f"поэтому `cos(α) = {ans}`.\nОтвет: **{ans}**."
            )
        else:
            # Find k * cos(2a) given sin(a)
            num, den = rng.choice([(1, 5), (2, 5), (3, 5), (4, 5), (1, 2), (1, 4), (3, 4)])
            # cos(2a) = 1 - 2*sin^2(a)
            sin_f = Fraction(num, den)
            cos2_f = 1 - 2 * sin_f * sin_f
            k = rng.choice([25, 50]) if den == 5 else rng.choice([8, 16, 32])
            ans_f = k * cos2_f
            ans = _fmt_num(ans_f)
            statement = f"Найдите `{k} · cos(2α)`, если `sin(α) = {_fmt_num(sin_f)}`."
            hints = [
                "Вырази `cos(2α)` только через `sin(α)` — так не понадобится даже искать `cos(α)`.",
                "Формула: `cos(2α) = 1 − 2sin²(α)`.",
                f"Подставь `sin(α) = {_fmt_num(sin_f)}` и умножь результат на `{k}`.",
            ]
            solution = (
                f"`cos(2α) = 1 − 2sin²(α) = 1 − 2·({_fmt_num(sin_f)})² = {_fmt_num(cos2_f)}`.\n"
                f"`{k} · cos(2α) = {k} · ({_fmt_num(cos2_f)}) = {ans}`.\nОтвет: **{ans}**."
            )
        return _task("math-7", "math", "ege", "7", 2, statement, ans, solution, hints)

    # difficulty 3: reduction + value OR simple equation least positive root
    mode = rng.choice(["reduction", "eq_sin"])
    if mode == "reduction":
        deg = rng.choice([30, 45, 60])
        k = rng.choice([2, 4, 6, 8, 10]) * (2 if deg == 60 else 1)
        shift = rng.choice([180, 360])
        angle = shift + deg
        if deg == 60:
            # cos(180 + 60) = -cos(60) = -0.5; cos(360 + 60) = +0.5
            sign = -1 if shift == 180 else 1
            ans_val = sign * (k // 2)
            statement = f"Найдите значение выражения `{k} · cos({angle}°)`."
            hints = [
                f"Разбей угол `{angle}°` как `{shift}° + {deg}°` и примени формулу приведения.",
                f"Меняется ли `cos` на `sin` при добавлении `{shift}°`? Нет — функция остаётся косинусом.",
                f"Проверь знак косинуса в четверти угла `{angle}°` и подставь `cos(60°) = 0.5`.",
            ]
            solution = (
                f"`cos({shift}° + 60°) = {'−' if sign < 0 else ''}cos(60°) = {'−' if sign < 0 else ''}0.5`.\n"
                f"Тогда `{k} · cos({angle}°) = {ans_val}`.\nОтвет: **{ans_val}**."
            )
            ans = str(ans_val)
        else:
            # sin(180 - 30) = 0.5, sin(180 + 30) = -0.5, sin(360 - 30) = -0.5
            a_val = rng.choice([150, 210, 330])
            sign = 1 if a_val == 150 else -1
            ans_val = sign * (k // 2)
            statement = f"Найдите значение выражения `{k} · sin({a_val}°)`."
            hints = [
                f"Представь `{a_val}°` через `180°` или `360°` и опорный угол `30°`.",
                f"В какой четверти находится `{a_val}°`? Какой там знак у синуса (`y`-координата)?",
                f"Подставь `sin(30°) = 0.5` со знаком и умножь на `{k}`.",
            ]
            solution = (
                f"Для `{a_val}°` опорный угол `30°`, знак синуса `{'+' if sign > 0 else '−'}`: "
                f"`sin({a_val}°) = {'+' if sign > 0 else '−'}0.5`.\n"
                f"`{k} · sin({a_val}°) = {ans_val}`.\nОтвет: **{ans_val}**."
            )
            ans = str(ans_val)
    else:
        # sin(pi*x / m) = 1/2 -> least positive x = m/6
        m = rng.choice([6, 12, 18, 24, 30])
        rhs_mode = rng.choice(["half", "one"])
        if rhs_mode == "half":
            ans = str(m // 6)
            statement = f"Решите уравнение `sin(πx / {m}) = 0.5`. В ответе запишите **наименьший положительный** корень."
            hints = [
                "Вспомни, при каких углах синус равен `0.5` (в радианах это `π/6` и `5π/6`).",
                f"Запиши `πx / {m} = π/6 + 2πk` и `πx / {m} = 5π/6 + 2πk`.",
                "Вырази `x` в обеих сериях и выбери самое маленькое положительное значение.",
            ]
            solution = (
                f"`πx / {m} = π/6 + 2πk` ⇒ `x = {m // 6} + {2 * m}k`, или `5π/6 + 2πk` ⇒ `x = {5 * m // 6} + {2 * m}k`.\n"
                f"Наименьший положительный корень: **{ans}**."
            )
        else:
            m2 = rng.choice([4, 8, 12, 16, 20])
            ans = str(m2 // 2)
            statement = f"Решите уравнение `sin(πx / {m2}) = 1`. В ответе запишите **наименьший положительный** корень."
            hints = [
                "В какой точке единичной окружности `sin(t) = 1`?",
                f"Приравняй аргумент `πx / {m2}` к `π/2 + 2πk`.",
                "Сократи `π` и вырази `x`, затем подставь `k = 0`.",
            ]
            solution = (
                f"`πx / {m2} = π/2 + 2πk` ⇒ `x = {m2 // 2} + {2 * m2}k`.\n"
                f"При `k = 0` получаем наименьший положительный корень: **{ans}**."
            )
    return _task("math-7", "math", "ege", "6", 3, statement, ans, solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-6 (Графы, Дейкстра и число путей DAG, КИМ 1, 13)
# ---------------------------------------------------------------------------

def _gen_inf6(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # Shortest path A -> E in 5-node weighted undirected graph
        names = ["A", "B", "C", "D", "E"]
        w_ab = rng.randint(2, 6)
        w_ac = rng.randint(3, 8)
        w_bc = rng.randint(1, 5)
        w_bd = rng.randint(2, 7)
        w_cd = rng.randint(1, 5)
        w_ce = rng.randint(4, 10)
        w_de = rng.randint(2, 6)
        edges = [(0, 1, w_ab), (0, 2, w_ac), (1, 2, w_bc), (1, 3, w_bd), (2, 3, w_cd), (2, 4, w_ce), (3, 4, w_de)]
        ans = _dijkstra(5, edges, 0, 4)
        e_text = ", ".join(f"{names[u]}-{names[v]}({w})" for u, v, w in edges)
        statement = (
            f"Дан неориентированный взвешенный граф с вершинами `A, B, C, D, E` и рёбрами: `{e_text}`. "
            "Найдите длину **кратчайшего пути** из `A` в `E`."
        )
        hints = [
            "Удобно идти методом Дейкстры: на каждом шаге фиксируй вершину с минимальным найденным расстоянием.",
            f"Стартовые оценки от `A`: `B = {w_ab}`, `C = {w_ac}`. Попробуй улучшить путь до `C` через `B`!",
            "Проверь все короткие маршруты до `E` (через `C` и через `D`) и выбери минимальную сумму весов.",
        ]
        solution = (
            f"Запустим алгоритм Дейкстры от `A` по рёбрам `{e_text}`.\n"
            f"Минимальное расстояние от `A` до `E` равно **{ans}**."
        )
        return _task("inf-6", "inf", "ege", "1", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        # Count paths in DAG A -> F with random optional edges
        nodes = ["A", "B", "C", "D", "E", "F"]
        base_edges: dict[str, list[str]] = {
            "A": ["B", "C"],
            "B": ["D"],
            "C": ["D", "E"],
            "D": ["F"],
            "E": ["F"],
            "F": [],
        }
        if rng.choice([True, False]):
            base_edges["A"].append("D")
        if rng.choice([True, False]):
            base_edges["B"].append("E")
        if rng.choice([True, False]):
            base_edges["B"].append("C")
        if rng.choice([True, False]):
            base_edges["D"].append("E")
        if rng.choice([True, False]):
            base_edges["C"].append("F")
        # Deduplicate while preserving order
        for k in base_edges:
            base_edges[k] = sorted(set(base_edges[k]))
        ans = _dag_count_paths(nodes, base_edges, "A", "F")
        desc = "; ".join(f"`{u} → {', '.join(vs)}`" for u, vs in base_edges.items() if vs)
        statement = (
            f"Задан ориентированный граф без циклов: {desc}. "
            "Сколько существует различных путей из вершины `A` в вершину `F`?"
        )
        hints = [
            "Подписывай у каждой вершины число путей из `A`: сначала `A = 1`.",
            "Число путей до вершины равно сумме чисел у всех вершин, из которых в неё ведут стрелки.",
            "Считай строго в порядке `A → B → C → D → E → F`, чтобы ничего не пропустить.",
        ]
        solution = (
            f"Считаем динамически (`dp[v] = ∑ dp[u]` для `u → v`), начиная с `dp[A] = 1`.\n"
            f"Для графа {desc} получаем `dp[F] = {ans}`.\nОтвет: **{ans}**."
        )
        return _task("inf-6", "inf", "ege", "13", 2, statement, str(ans), solution, hints)

    # difficulty 3: DAG count paths passing through a mandatory node OR avoiding a node
    nodes = ["A", "B", "C", "D", "E", "F"]
    edges: dict[str, list[str]] = {
        "A": ["B", "C", "D"],
        "B": ["C", "E"],
        "C": ["D", "E"],
        "D": ["E", "F"],
        "E": ["F"],
        "F": [],
    }
    if rng.choice([True, False]):
        edges["B"].append("D")
    if rng.choice([True, False]):
        edges["C"].append("F")
    if rng.choice([True, False]):
        edges["A"].append("E")
    for k in edges:
        edges[k] = sorted(set(edges[k]))

    must_or_avoid = rng.choice(["must", "avoid"])
    target = rng.choice(["C", "D", "E"])
    if must_or_avoid == "must":
        ans = _dag_count_paths(nodes, edges, "A", "F", must=target)
        cond_txt = f"**обязательно проходящих** через вершину `{target}`"
        hints = [
            f"Разбей путь `A → F` через `{target}` на две части: `(пути A → {target})` и `(пути {target} → F)`.",
            "Сначала посчитай число путей от `A` до обязательной вершины, игнорируя не ведущие в неё ветви.",
            f"Затем посчитай пути от `{target}` до `F` и **перемножь** два результата.",
        ]
    else:
        ans = _dag_count_paths(nodes, edges, "A", "F", avoid=target)
        cond_txt = f"**не проходящих** через вершину `{target}`"
        hints = [
            f"Просто вычеркни вершину `{target}` и все входящие/исходящие из неё стрелки.",
            "После удаления положи `dp[A] = 1` и иди в порядке `A → ... → F`.",
            "Для каждой оставшейся вершины сложи `dp` всех её оставшихся предков.",
        ]
    desc = "; ".join(f"`{u} → {', '.join(vs)}`" for u, vs in edges.items() if vs)
    statement = (
        f"Задан ориентированный граф без циклов: {desc}. "
        f"Сколько существует путей из `A` в `F`, {cond_txt}?"
    )
    solution = (
        f"Вычисляем динамикой для графа {desc} с условием ({cond_txt.replace('**', '')}).\n"
        f"Итоговое количество путей: **{ans}**."
    )
    return _task("inf-6", "inf", "ege", "13", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-7 (Теория игр, 1 и 2 кучи камней, КИМ 19–21)
# ---------------------------------------------------------------------------

def _gen_inf7(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # 1 pile: +1, *2, target >= T; find min S where Petya wins in 1 move (W1) or max S where S doesn't win immediately
        mult = rng.choice([2, 3])
        add = rng.choice([1, 2, 3])
        target = rng.randint(25, 65)
        # Petya wins in 1 move iff max(S+add, S*mult) >= target => S >= ceil(target/mult)
        ans = (target + mult - 1) // mult
        statement = (
            f"В одной куче `S` камней. За ход можно добавить `{add}` камень/камня или умножить кучу на `{mult}`. "
            f"Побеждает тот, кто получит не менее `{target}` камней. "
            "При каком **минимальном** `S` Петя может выиграть своим **первым ходом**?"
        )
        hints = [
            f"Какой из двух ходов (`+{add}` или `×{mult}`) быстрее увеличивает кучу при больших `S`?",
            f"Найди наименьшее целое `S`, для которого `{mult} · S ≥ {target}`.",
            "Не забудь округлить результат деления **вверх**!",
        ]
        solution = (
            f"Самый сильный ход — умножение на `{mult}`. Нужно `{mult}·S ≥ {target}` ⇒ `S ≥ {target / mult:.2f}`.\n"
            f"Минимальное целое значение: **{ans}** (проверка: `{mult}·{ans} = {mult * ans} ≥ {target}`, "
            f"`{mult}·{ans - 1} = {mult * (ans - 1)} < {target}`)."
        )
        return _task("inf-7", "inf", "ege", "19", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        # 1 pile: +add, *mult, target T; find exact S that is L1 (Vanya wins in 1 move after ANY Petya move)
        add = rng.choice([1, 2])
        mult = 2
        # Choose T cleanly so W1 = [ceil(T/2), T-1] and L1 = ceil(T/2) - 1
        target = rng.randrange(30, 72, 2)
        w1_min = (target + 1) // 2
        l1 = w1_min - 1
        # Check: from l1, l1+add < w1_min only if add == 1? Wait: if add == 2, l1+2 > w1_min!
        # So solve EXACTLY with DP!
        @lru_cache(maxsize=None)
        def status(s: int) -> int:
            # Returns: 1 (W1), -1 (L1), 2 (W2), -2 (L2), 0 (other)
            if s >= target:
                return 0
            nxts = [s + add, s * mult]
            if any(n >= target for n in nxts):
                return 1
            st_n = [status(n) for n in nxts]
            if all(x == 1 for x in st_n):
                return -1
            if any(x == -1 for x in st_n):
                return 2
            if all(x in (1, 2) for x in st_n):
                return -2
            return 0

        # Ensure exact unique L1 if possible, else ask largest S where Vanya wins in 1 move
        cands = [s for s in range(1, target) if status(s) == -1]
        if not cands:
            add = 1
            status.cache_clear()
            cands = [s for s in range(1, target) if status(s) == -1]
        ans = max(cands)
        statement = (
            f"Одна куча `S` камней. Ходы: `+{add}` или `×{mult}`. Победа при `≥ {target}` камнях. "
            "Петя не может выиграть за один ход, но **при любом** его ходе Ваня выигрывает своим первым ходом. "
            "Укажите **наибольшее** такое `S`."
        )
        hints = [
            f"Сначала определи диапазон выигрыша за 1 ход `W₁`: все `S`, из которых `S×{mult} ≥ {target}` (но `S < {target}`).",
            f"Здесь `W₁ = [{w1_min}, {target - 1}]`. Для нужной позиции `S` оба хода `S+{add}` и `S×{mult}` должны вести в `W₁`!",
            f"Проверь `S = {w1_min - 1}`, `{w1_min - 2}`, ... пока оба хода не попадут внутрь `[{w1_min}, {target - 1}]`.",
        ]
        solution = (
            f"Победа в 1 ход (`W₁`): от `{w1_min}` до `{target - 1}`.\n"
            f"Проверяя позиции ниже `{w1_min}` (позиция `L₁`: оба хода ведут в `W₁`), находим подходящее `S = {ans}`.\n"
            f"Ответ: **{ans}**."
        )
        return _task("inf-7", "inf", "ege", "20", 2, statement, str(ans), solution, hints)

    # difficulty 3: 1 pile exact W2 (Petya wins in 2 moves, not 1) or 2 piles min S where Vanya wins after bad Petya move
    mode = rng.choice(["w2_one_pile", "two_piles_bad_move"])
    if mode == "w2_one_pile":
        add = 1
        mult = 2
        target = rng.randrange(31, 69, 2)

        @lru_cache(maxsize=None)
        def st(s: int) -> int:
            if s >= target:
                return 0
            nxts = [s + add, s * mult]
            if any(n >= target for n in nxts):
                return 1
            sn = [st(n) for n in nxts]
            if all(x == 1 for x in sn):
                return -1
            if any(x == -1 for x in sn):
                return 2
            if all(x in (1, 2) for x in sn):
                return -2
            return 0

        w2_list = [s for s in range(1, target) if st(s) == 2]
        ans = min(w2_list)
        statement = (
            f"Одна куча `S` камней. Ходы: `+1` или `×2`. Победа при `≥ {target}` камнях. "
            "Найдите **минимальное** `S`, при котором у Пети есть выигрышная стратегия: "
            "он **не может** выиграть первым ходом, но гарантированно выигрывает **вторым** ходом."
        )
        hints = [
            "Чтобы Петя выиграл вторым ходом, он должен первым ходом отправить Ваню в проигрышную позицию `L₁`.",
            f"Найди границу `W₁ = [{(target + 1) // 2}, {target - 1}]` и от неё — позицию `L₁ = {(target + 1) // 2 - 1}`.",
            "Из каких минимальных `S` можно за один ход (`+1` или `×2`) попасть точно в `L₁`?",
        ]
        solution = (
            f"Проигрышная за 1 ход позиция: `L₁ = {(target + 1) // 2 - 1}`.\n"
            f"Позиции `W₂` — те, из которых можно попасть в `L₁` за один ход: `{w2_list}`.\n"
            f"Минимальное значение: **{ans}**."
        )
        return _task("inf-7", "inf", "ege", "20", 3, statement, str(ans), solution, hints)

    # 2 piles: (a, S), moves +1 or *2 to either pile, win when sum >= target.
    # Classic EGE #19 question: min S such that Vanya wins in 1 move after an UNSUCCESSFUL first move by Petya.
    a = rng.randint(5, 11)
    target = rng.randint(55, 89)
    # Most aggressive sequence of 2 moves: double the larger pile twice -> max(a, S)*4 + min(a, S) >= target
    ans = None
    for s in range(1, target - a):
        # Petya's move (from a, s) -> (a1, s1), doesn't win yet; then Vanya wins in 1 move
        can_lose_in_1 = False
        for a1, s1 in ((a + 1, s), (a * 2, s), (a, s + 1), (a, s * 2)):
            if a1 + s1 >= target:
                continue
            if max(a1 + 1 + s1, a1 * 2 + s1, a1 + s1 + 1, a1 + s1 * 2) >= target:
                can_lose_in_1 = True
                break
        if can_lose_in_1:
            ans = s
            break
    statement = (
        f"Две кучи: в первой `{a}` камней, во второй `S` камней (`1 ≤ S < {target - a}`). "
        "За ход можно добавить `1` камень в любую кучу или удвоить любую кучу. "
        f"Победа, когда сумма камней ≥ `{target}`. "
        "Найдите **минимальное** `S`, при котором Ваня выигрывает первым ходом после **неудачного** первого хода Пети."
    )
    hints = [
        "При неудачном ходе Пети игроки обычно оба раза удваивают **большую** кучу.",
        f"Проверь неравенство для суммы `{a} + 4·S ≥ {target}` (если `S ≥ {a}`) — не забудь проверить и случай `4·{a} + S ≥ {target}`!",
        "Подставь найденное `S` и убедись, что Петя сам не выигрывает первым ходом, а после `S → 2S` Ваня побеждает ходом `2S → 4S`.",
    ]
    solution = (
        f"Перебирая минимальное `S`, при котором существует невыигрышный ход Пети с последующим выигрышем Вани в 1 ход "
        f"(обычно `S → 2S → 4S`, если `S ≥ {a}`), получаем минимальное `S = {ans}`.\nОтвет: **{ans}**."
    )
    return _task("inf-7", "inf", "ege", "19", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-4 (Прогрессии, КИМ 14)
# ---------------------------------------------------------------------------

def _gen_ogemath4(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        a1 = rng.randint(-10, 20)
        d = rng.choice([-5, -4, -3, -2, 2, 3, 4, 5, 6, 7])
        n = rng.randint(6, 15)
        ans = a1 + (n - 1) * d
        statement = f"В арифметической прогрессии `a₁ = {a1}`, разность `d = {d}`. Найдите `{n}`-й член прогрессии `a_{n}`."
        hints = [
            "Вспомни формулу n-го члена арифметической прогрессии: `aₙ = a₁ + d·(n − 1)`.",
            f"Сколько шагов по `{d}` нужно сделать от `a₁` до `a_{n}`? Не `{n}`, а на `1` меньше!",
            f"Вычисли `{a1} + ({d}) · {n - 1}`.",
        ]
        solution = f"`a_{n} = a₁ + d(n − 1) = {a1} + ({d}) · {n - 1} = {a1} + {d * (n - 1)} = {ans}`.\nОтвет: **{ans}**."
        return _task("oge-math-4", "math", "oge", "14", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        mode = rng.choice(["arith_sum", "geom_term"])
        if mode == "arith_sum":
            a1 = rng.randint(2, 18)
            d = rng.randint(2, 7)
            n = rng.randrange(6, 16, 2)
            an = a1 + (n - 1) * d
            ans = ((a1 + an) * n) // 2
            statement = f"Арифметическая прогрессия задана `a₁ = {a1}` и `d = {d}`. Найдите сумму первых `{n}` её членов (`S_{n}`)."
            hints = [
                "Сначала найди последний член `aₙ = a₁ + d·(n − 1)`.",
                "Потом примени формулу суммы: `Sₙ = (a₁ + aₙ) · n / 2`.",
                f"Здесь `a_{n} = {an}` — подставь в формулу и проверь деление на `2`.",
            ]
            solution = (
                f"`a_{n} = {a1} + {d}·{n - 1} = {an}`.\n"
                f"`S_{n} = ({a1} + {an}) · {n} / 2 = {ans}`.\nОтвет: **{ans}**."
            )
        else:
            b1 = rng.choice([2, 3, 4, 5, -2, -3])
            q = rng.choice([2, 3, -2])
            n = rng.randint(4, 6) if abs(q) == 2 else rng.randint(3, 5)
            ans = b1 * (q ** (n - 1))
            statement = f"В геометрической прогрессии `b₁ = {b1}`, знаменатель `q = {q}`. Найдите `b_{n}`."
            hints = [
                "Вспомни формулу `bₙ = b₁ · q^(n − 1)`.",
                f"Обрати внимание на степень: нужно возвести `q = {q}` в степень `{n - 1}`, следя за знаком!",
                f"Вычисли `{b1} · ({q})^{n - 1}`.",
            ]
            solution = f"`b_{n} = {b1} · ({q})^{n - 1} = {b1} · {q ** (n - 1)} = {ans}`.\nОтвет: **{ans}**."
        return _task("oge-math-4", "math", "oge", "14", 2, statement, str(ans), solution, hints)

    # difficulty 3: word problem (amphitheater rows or geom sum)
    mode = rng.choice(["amphitheater", "geom_sum"])
    if mode == "amphitheater":
        a1 = rng.randint(14, 30)
        d = rng.randint(2, 5)
        n = rng.randint(8, 16)
        an = a1 + (n - 1) * d
        ans = ((a1 + an) * n) // 2
        statement = (
            f"В амфитеатре `{n}` рядов. В первом ряду `{a1}` мест, а в каждом следующем на `{d}` места/мест больше, чем в предыдущем. "
            "Сколько всего мест в амфитеатре?"
        )
        hints = [
            "Это арифметическая прогрессия: число мест в первом ряду — `a₁`, прирост — `d`, число рядов — `n`.",
            f"Найди количество мест в последнем (`{n}`-м) ряду по формуле `aₙ = a₁ + d·(n − 1)`.",
            "Сложи первый и последний ряды, умножь на `n` и раздели на `2`.",
        ]
        solution = (
            f"В `{n}`-м ряду: `a_{n} = {a1} + {d}·{n - 1} = {an}` мест.\n"
            f"Всего мест: `S_{n} = ({a1} + {an}) · {n} / 2 = {ans}`.\nОтвет: **{ans}**."
        )
    else:
        b1 = rng.choice([2, 3, 4, 5])
        q = rng.choice([2, 3])
        n = rng.randint(4, 6) if q == 2 else rng.randint(4, 5)
        ans = b1 * (q ** n - 1) // (q - 1)
        statement = f"В геометрической прогрессии `b₁ = {b1}`, `q = {q}`. Найдите сумму первых `{n}` её членов (`S_{n}`)."
        hints = [
            "Используй формулу суммы геометрической прогрессии `Sₙ = b₁ · (qⁿ − 1) / (q − 1)`.",
            f"Посчитай `{q}^{n}` и вычти `1`.",
            f"Умножь на `{b1}` и раздели на `{q - 1}`.",
        ]
        solution = f"`S_{n} = {b1} · ({q}^{n} − 1) / ({q} − 1) = {b1} · {q ** n - 1} / {q - 1} = {ans}`.\nОтвет: **{ans}**."
    return _task("oge-math-4", "math", "oge", "14", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-5 (Вероятность и статистика ОГЭ, КИМ 10)
# ---------------------------------------------------------------------------

def _gen_ogemath5(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        total = rng.choice([10, 20, 25, 40, 50, 100])
        fav = rng.randint(1, total - 1)
        ans_f = Fraction(fav, total)
        ans = _fmt_num(ans_f)
        statement = (
            f"На стойке музея `{total}` аудиогидов: `{fav}` из них настроены на русский язык, остальные — на английский. "
            "Посетитель наугад берёт один аудиогид. Найдите вероятность того, что он настроен на **русский язык**."
        )
        hints = [
            "Классическая вероятность равна отношению числа нужных аудиогидов ко всем аудиогидам на стойке.",
            f"Подходящих вариантов `{fav}`, всего равновероятных вариантов `{total}`.",
            f"Запиши отношение `{fav}/{total}` как десятичную дробь.",
        ]
        solution = f"`P = {fav} / {total} = {ans}`.\nОтвет: **{ans}**."
        return _task("oge-math-5", "math", "oge", "10", 1, statement, ans, solution, hints)

    if difficulty == 2:
        mode = rng.choice(["complement", "range_stat"])
        if mode == "complement":
            total = rng.choice([20, 25, 40, 50, 100])
            bad = rng.randint(1, max(2, total // 5))
            good = total - bad
            ans = _fmt_num(Fraction(good, total))
            statement = (
                f"Туристический клуб получил `{total}` магнитных компасов; `{bad}` из них не прошли поверку стрелки. "
                "Найдите вероятность того, что случайно выбранный компас **прошёл поверку**."
            )
            hints = [
                "В условии даны не прошедшие поверку компасы, а спрашивают про прошедшие — это противоположная группа.",
                f"Количество компасов, прошедших поверку: `{total} − {bad}`.",
                f"Подели полученное число на `{total}` и запиши ответ десятичной дробью.",
            ]
            solution = f"Прошли поверку: `{total} − {bad} = {good}`.\n`P = {good} / {total} = {ans}`.\nОтвет: **{ans}**."
        else:
            nums = [rng.randint(2, 30) for _ in range(5)]
            while len(set(nums)) < 4:
                nums = [rng.randint(2, 30) for _ in range(5)]
            ans_val = max(nums) - min(nums)
            ans = str(ans_val)
            seq = ", ".join(str(x) for x in nums)
            statement = f"Дан набор чисел: `{seq}`. Найдите **размах** этого набора."
            hints = [
                "Размах — это разница между самым большим и самым маленьким числом.",
                "Упорядочи числа по возрастанию, чтобы не ошибиться.",
                f"Вычти `min` из `max`: `{max(nums)} − {min(nums)}`.",
            ]
            solution = f"Упорядочим: `{sorted(nums)}`. `max = {max(nums)}`, `min = {min(nums)}`, размах = `{ans}`.\nОтвет: **{ans}**."
        return _task("oge-math-5", "math", "oge", "10", 2, statement, ans, solution, hints)

    # difficulty 3: mean / median comparison or 2-step probability
    mode = rng.choice(["mean_median", "two_events"])
    if mode == "mean_median":
        vals = sorted([rng.randint(3, 25) for _ in range(5)])
        # Adjust last value so sum is divisible by 5
        rem = sum(vals) % 5
        vals[-1] += (5 - rem) % 5
        rng_vals = vals[:]
        rng.shuffle(rng_vals)
        mean_v = sum(vals) // 5
        med_v = vals[2]
        if mean_v == med_v:
            vals[-1] += 5
            mean_v = sum(vals) // 5
            rng_vals = vals[:]
            rng.shuffle(rng_vals)
        ans = str(abs(mean_v - med_v))
        seq = ", ".join(str(x) for x in rng_vals)
        statement = f"Дан ряд чисел: `{seq}`. Найдите модуль разности между **средним арифметическим** и **медианой** этого ряда."
        hints = [
            "Чтобы найти медиану из 5 чисел, сначала расставь их по возрастанию и возьми среднее (3-е по счёту).",
            "Среднее арифметическое — это сумма всех 5 чисел, делённая на 5.",
            "Вычти одно значение из другого и возьми модуль (неотрицательный результат).",
        ]
        solution = (
            f"Отсортированный ряд: `{vals}`.\n"
            f"Медиана = `{med_v}`, среднее = `{sum(vals)} / 5 = {mean_v}`.\n"
            f"`|{mean_v} − {med_v}| = {ans}`.\nОтвет: **{ans}**."
        )
    else:
        p1_num = rng.randint(1, 4)
        p2_num = rng.randint(1, 4)
        # probabilities out of 5 -> product out of 25 (clean 2-decimal)
        p1 = Fraction(p1_num, 5)
        p2 = Fraction(p2_num, 5)
        ans = _fmt_num(p1 * p2)
        statement = (
            f"Два независимых датчика срабатывают с вероятностями `{_fmt_num(p1)}` и `{_fmt_num(p2)}`. "
            "Найдите вероятность того, что сработают **оба** датчика."
        )
        hints = [
            "События независимы — нужно сложить или перемножить их вероятности?",
            "Вероятность одновременного наступления независимых событий равна их произведению.",
            f"Посчитай `{_fmt_num(p1)} · {_fmt_num(p2)}`.",
        ]
        solution = f"`P = {_fmt_num(p1)} · {_fmt_num(p2)} = {ans}`.\nОтвет: **{ans}**."
    return _task("oge-math-5", "math", "oge", "10", 3, statement, ans, solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-4 (Графы и пути ОГЭ, КИМ 4, 9)
# ---------------------------------------------------------------------------

def _gen_ogeinf4(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        names = ["A", "B", "C", "D"]
        w_ab = rng.randint(2, 7)
        w_ac = rng.randint(3, 9)
        w_ad = rng.randint(9, 15)
        w_bc = rng.randint(1, 5)
        w_bd = rng.randint(3, 9)
        w_cd = rng.randint(1, 6)
        edges = [(0, 1, w_ab), (0, 2, w_ac), (0, 3, w_ad), (1, 2, w_bc), (1, 3, w_bd), (2, 3, w_cd)]
        ans = _dijkstra(4, edges, 0, 3)
        e_text = ", ".join(f"{names[u]}-{names[v]}={w}" for u, v, w in edges)
        statement = (
            f"Между населёнными пунктами `A, B, C, D` есть дороги: `{e_text}`. "
            "Определите длину **кратчайшего пути** между пунктами `A` и `D`."
        )
        hints = [
            "Не бери сразу прямую дорогу `A-D` — почти всегда объезд короче!",
            "Выпиши маршруты: `A-D`, `A-B-D`, `A-C-D`, `A-B-C-D`, `A-C-B-D`.",
            "Сложи длины каждого маршрута и выбери минимум.",
        ]
        solution = f"Сравнивая все маршруты из `A` в `D` по дорогам `{e_text}`, получаем минимум: **{ans}**."
        return _task("oge-inf-4", "inf", "oge", "4", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        nodes = ["А", "Б", "В", "Г", "Д"]
        edges: dict[str, list[str]] = {
            "А": ["Б", "В"],
            "Б": ["Г"],
            "В": ["Г", "Д"],
            "Г": ["Д"],
            "Д": [],
        }
        if rng.choice([True, False]):
            edges["А"].append("Г")
        if rng.choice([True, False]):
            edges["Б"].append("В")
        if rng.choice([True, False]):
            edges["Б"].append("Д")
        for k in edges:
            edges[k] = sorted(set(edges[k]))
        ans = _dag_count_paths(nodes, edges, "А", "Д")
        desc = "; ".join(f"`{u} → {', '.join(vs)}`" for u, vs in edges.items() if vs)
        statement = (
            f"На схеме дорог (без циклов) показаны направления: {desc}. "
            "Сколько существует различных путей из города `А` в город `Д`?"
        )
        hints = [
            "Поставь рядом с городом `А` цифру `1`.",
            "Для каждого следующего города сложи числа всех городов, откуда в него приходят стрелки.",
            "Двигайся по порядку: `А → Б → В → Г → Д`.",
        ]
        solution = f"Суммируя входящие стрелки для {desc}, получаем `Д = {ans}`.\nОтвет: **{ans}**."
        return _task("oge-inf-4", "inf", "oge", "9", 2, statement, str(ans), solution, hints)

    # difficulty 3: 5-node shortest path OR DAG passing through mandatory node
    if rng.choice([True, False]):
        nodes = ["А", "Б", "В", "Г", "Д", "Е"]
        edges = {
            "А": ["Б", "В", "Г"],
            "Б": ["В", "Д"],
            "В": ["Г", "Д"],
            "Г": ["Д", "Е"],
            "Д": ["Е"],
            "Е": [],
        }
        if rng.choice([True, False]):
            edges["В"].append("Е")
        for k in edges:
            edges[k] = sorted(set(edges[k]))
        must = rng.choice(["В", "Г", "Д"])
        ans = _dag_count_paths(nodes, edges, "А", "Е", must=must)
        desc = "; ".join(f"`{u} → {', '.join(vs)}`" for u, vs in edges.items() if vs)
        statement = (
            f"Задана схема дорог: {desc}. "
            f"Сколько различных путей ведут из `А` в `Е`, **проходя через город `{must}`**?"
        )
        hints = [
            f"Удали мысленно пути, которые обходят `{must}` стороной.",
            f"Посчитай отдельно количество путей `А → {must}` и `{must} → Е`.",
            "Перемножь эти два числа!",
        ]
        solution = f"Разделяем маршрут в городе `{must}`: `(А → {must}) · ({must} → Е) = {ans}`.\nОтвет: **{ans}**."
        return _task("oge-inf-4", "inf", "oge", "9", 3, statement, str(ans), solution, hints)

    names = ["A", "B", "C", "D", "E"]
    w_ab = rng.randint(1, 5)
    w_ac = rng.randint(2, 7)
    w_bc = rng.randint(1, 4)
    w_bd = rng.randint(3, 8)
    w_cd = rng.randint(1, 5)
    w_ce = rng.randint(5, 11)
    w_de = rng.randint(1, 5)
    edges_w = [(0, 1, w_ab), (0, 2, w_ac), (1, 2, w_bc), (1, 3, w_bd), (2, 3, w_cd), (2, 4, w_ce), (3, 4, w_de)]
    ans = _dijkstra(5, edges_w, 0, 4)
    e_text = ", ".join(f"{names[u]}-{names[v]}={w}" for u, v, w in edges_w)
    statement = (
        f"Дана сеть дорог между пунктами `A, B, C, D, E`: `{e_text}`. "
        "Найдите длину **кратчайшего пути** из `A` в `E`."
    )
    hints = [
        "Построй таблицу кратчайших расстояний от `A` шаг за шагом (алгоритм Дейкстры).",
        f"Проверь, не короче ли дойти до `C` через `B` (`{w_ab} + {w_bc}` против `{w_ac}`).",
        "После фиксации `C` и `D` выбери минимум для `E`.",
    ]
    solution = f"По алгоритму Дейкстры для `{e_text}` кратчайший путь `A → E` равен **{ans}**."
    return _task("oge-inf-4", "inf", "oge", "4", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-5 (Простые алгоритмы исполнителей, КИМ 5)
# ---------------------------------------------------------------------------

def _gen_ogeinf5(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # Execute a 5-command program using 1: +a, 2: *2
        x0 = rng.randint(1, 7)
        a = rng.randint(1, 5)
        prog = "".join(rng.choice(["1", "2"]) for _ in range(5))
        while "2" not in prog or "1" not in prog:
            prog = "".join(rng.choice(["1", "2"]) for _ in range(5))
        x = x0
        steps = []
        for ch in prog:
            if ch == "1":
                nx = x + a
                steps.append(f"`{x} + {a} = {nx}`")
            else:
                nx = x * 2
                steps.append(f"`{x} × 2 = {nx}`")
            x = nx
        ans = str(x)
        statement = (
            f"У исполнителя две команды: `1` — прибавь `{a}`, `2` — умножь на `2`. "
            f"Какое число получится из числа `{x0}` после выполнения программы `{prog}`?"
        )
        hints = [
            "Выполняй команды строго слева направо, не меняя порядок.",
            f"Команда `1` прибавляет `{a}`, команда `2` умножает текущее число на `2`.",
            "Перепроверь каждый шаг записи: " + f"старт `{x0}` → 5 действий.",
        ]
        solution = "По шагам: " + " → ".join(steps) + f".\nОтвет: **{ans}**."
        return _task("oge-inf-5", "inf", "oge", "5", 1, statement, ans, solution, hints)

    if difficulty == 2:
        # Find unknown parameter b (>= 2) in command 2: *b (or 1: +1, 2: *b)
        mode = rng.choice(["find_mult", "find_add"])
        if mode == "find_mult":
            x0 = rng.randint(2, 6)
            b = rng.randint(2, 6)
            # program 11211: ((x0 + 2) * b) + 2
            k1 = rng.randint(1, 3)
            k2 = rng.randint(1, 3)
            prog = "1" * k1 + "2" + "1" * k2
            res = (x0 + k1) * b + k2
            ans = str(b)
            statement = (
                f"Исполнитель имеет команды: `1` — прибавь `1`, `2` — умножь на `b` (`b ≥ 2`). "
                f"Программа `{prog}` переводит число `{x0}` в число `{res}`. Найдите `b`."
            )
            hints = [
                "Пройди программу как уравнение, подставляя переменную `b`.",
                f"Сначала `{k1}` раз прибавь `1` к `{x0}`, затем умножь на `b`, затем прибавь `{k2}`.",
                f"Реши линейное уравнение `({x0 + k1}) · b + {k2} = {res}`.",
            ]
            solution = (
                f"После команд `{prog}`: `({x0} + {k1})·b + {k2} = {res}` ⇒ `{x0 + k1}·b = {res - k2}` ⇒ `b = {b}`.\n"
                f"Ответ: **{ans}**."
            )
        else:
            x0 = rng.randint(1, 6)
            b = rng.randint(2, 9)
            k_left = rng.randint(1, 2)
            k_right = rng.randint(1, 2)
            prog = "1" * k_left + "2" + "1" * k_right
            # 1: *2, 2: +b
            res = (x0 * (2 ** k_left) + b) * (2 ** k_right)
            ans = str(b)
            statement = (
                f"Исполнитель имеет команды: `1` — умножь на `2`, `2` — прибавь `b`. "
                f"Программа `{prog}` переводит число `{x0}` в число `{res}`. Найдите `b`."
            )
            hints = [
                f"Запиши действие команд по порядку, начиная с `{x0}`.",
                f"Перед командой `2` число равно `{x0 * (2 ** k_left)}`, а после неё умножается на `{2 ** k_right}`.",
                f"Уравнение: `({x0 * (2 ** k_left)} + b) · {2 ** k_right} = {res}`.",
            ]
            solution = (
                f"`({x0 * (2 ** k_left)} + b) · {2 ** k_right} = {res}` ⇒ "
                f"`{x0 * (2 ** k_left)} + b = {res // (2 ** k_right)}` ⇒ `b = {b}`.\nОтвет: **{ans}**."
            )
        return _task("oge-inf-5", "inf", "oge", "5", 2, statement, ans, solution, hints)

    # difficulty 3: find min number of commands from start to target using +1, *2 (exact BFS!)
    start = rng.randint(1, 5)
    target = rng.randint(20, 65)
    # BFS shortest path with ops +1, *2
    from collections import deque

    q = deque([(start, 0)])
    seen = {start}
    steps_ans = 0
    while q:
        u, d = q.popleft()
        if u == target:
            steps_ans = d
            break
        for v in (u + 1, u * 2):
            if v <= target and v not in seen:
                seen.add(v)
                q.append((v, d + 1))
    ans = str(steps_ans)
    statement = (
        f"У исполнителя две команды: `1` — прибавь `1`, `2` — умножь на `2`. "
        f"Какое **минимальное** число команд требуется, чтобы получить из числа `{start}` число `{target}`?"
    )
    hints = [
        f"Удобнее идти **обратно** от `{target}` к `{start}`: если число чётное (и деление на 2 не уводит ниже `{start}`), дели на 2!",
        "Если число нечётное — вычитай `1`, чтобы сделать его чётным.",
        "Посчитай общее количество шагов (вычитаний 1 и делений на 2) до получения старта.",
    ]
    solution = (
        f"Жадным обратным ходом от `{target}` к `{start}` (делим чётные на 2, пока результат ≥ `{start}`, иначе вычитаем 1) "
        f"получаем минимум **{ans}** команд(ы)."
    )
    return _task("oge-inf-5", "inf", "oge", "5", 3, statement, ans, solution, hints)


MORE_GENERATORS: dict[str, Callable[[int, random.Random], dict[str, Any]]] = {
    "math-6": _gen_math6,
    "math-7": _gen_math7,
    "inf-6": _gen_inf6,
    "inf-7": _gen_inf7,
    "oge-math-4": _gen_ogemath4,
    "oge-math-5": _gen_ogemath5,
    "oge-inf-4": _gen_ogeinf4,
    "oge-inf-5": _gen_ogeinf5,
}
