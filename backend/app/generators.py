from __future__ import annotations

import random
from typing import Any


def _fmt_num(x: int | float) -> str:
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)


def _fmt_term(coef: int, var: str, first: bool = False) -> str:
    if coef == 0:
        return ""
    sign = "-" if coef < 0 else "+"
    abs_c = abs(coef)
    if var:
        body = f"{var}" if abs_c == 1 else f"{abs_c}{var}"
    else:
        body = f"{abs_c}"
    if first:
        return f"-{body}" if coef < 0 else body
    return f" {sign} {body}"


def _quadratic_expr(a: int, b: int, c: int, var: str = "x") -> str:
    parts = [_fmt_term(a, f"{var}²", first=True)]
    if b:
        parts.append(_fmt_term(b, var, first=False))
    if c:
        parts.append(_fmt_term(c, "", first=False))
    return "".join(parts)


# ---------------------------------------------------------------------------
# math-1: Квадратные уравнения и теорема Виета
# ---------------------------------------------------------------------------

def _gen_math1(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        r1 = rng.randint(-9, 9)
        r2 = rng.randint(-9, 9)
        while r1 == r2 or (r1 == 0 and r2 == 0):
            r2 = rng.randint(-9, 9)
        b = -(r1 + r2)
        c = r1 * r2
        expr = _quadratic_expr(1, b, c)
        ask_mode = rng.choice(["both", "smaller", "larger"])
        lo, hi = sorted((r1, r2))
        if ask_mode == "both":
            statement = f"Решите уравнение `{expr} = 0`. Если корней несколько, запишите их через точку с запятой (например, `-2; 5`)."
            answer = f"{lo}; {hi}"
        elif ask_mode == "smaller":
            statement = f"Решите уравнение `{expr} = 0`. В ответе укажите **меньший** корень."
            answer = str(lo)
        else:
            statement = f"Решите уравнение `{expr} = 0`. В ответе укажите **больший** корень."
            answer = str(hi)
        hints = [
            "Уравнение приведённое (`a = 1`). Попробуй вспомнить теорему Виета: чему равны сумма и произведение корней?",
            f"Нужны два числа, сумма которых равна `{-b}`, а произведение равно `{c}`. Проверь знаки!",
            f"Разложи свободный член `{c}` на множители и сверь их сумму с `{-b}`, затем внимательно прочитай, что просят записать в ответ.",
        ]
        solution = (
            f"По теореме Виета для `{expr} = 0`: `x₁ + x₂ = {-b}`, `x₁ · x₂ = {c}`.\n"
            f"Подходят числа `{lo}` и `{hi}` (проверка: `{lo} + ({hi}) = {lo + hi}`, `{lo} · ({hi}) = {lo * hi}`).\n"
            f"Ответ: **{answer}**."
        )
        return {
            "topic_id": "math-1",
            "subject": "math",
            "exam_type": "ege",
            "kim_number": "6",
            "difficulty": 1,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    if difficulty == 2:
        a = rng.choice([2, 3, 4])
        # Integer roots r1, r2 ensure exact neat answer
        r1 = rng.randint(-6, 6)
        r2 = rng.randint(-6, 6)
        while r1 == r2 or r1 == 0 or r2 == 0:
            r1 = rng.randint(-6, 6)
            r2 = rng.randint(-6, 6)
        b = -a * (r1 + r2)
        c = a * r1 * r2
        expr = _quadratic_expr(a, b, c)
        lo, hi = sorted((r1, r2))
        ask = rng.choice(["both", "sum_abs", "larger"])
        if ask == "both":
            statement = f"Решите квадратное уравнение `{expr} = 0`. Запишите корни через точку с запятой."
            answer = f"{lo}; {hi}"
        elif ask == "sum_abs":
            statement = f"Найдите корни уравнения `{expr} = 0`. В ответе запишите сумму их модулей (`|x₁| + |x₂|`)."
            answer = str(abs(lo) + abs(hi))
        else:
            statement = f"Найдите корни уравнения `{expr} = 0`. В ответе запишите **больший** корень."
            answer = str(hi)
        disc = b * b - 4 * a * c
        sqrt_d = int(round(disc ** 0.5))
        hints = [
            "Сначала проверь, можно ли разделить все коэффициенты на `a`, или сразу вычисли дискриминант `D = b² − 4ac`.",
            f"Коэффициенты: `a = {a}`, `b = {b}`, `c = {c}`. Не потеряй минус в `b` и в формуле `−b ± √D`!",
            f"Здесь `D = {disc}`, `√D = {sqrt_d}`. Подставь в `x = (−b ± √D) / (2a)` и проверь, что именно требуется в ответе.",
        ]
        solution = (
            f"Вычислим дискриминант: `D = ({b})² − 4·{a}·({c}) = {disc} = {sqrt_d}²`.\n"
            f"Корни: `x = ({-b} ± {sqrt_d}) / {2 * a}`, откуда `x₁ = {lo}`, `x₂ = {hi}`.\n"
            f"Ответ: **{answer}**."
        )
        return {
            "topic_id": "math-1",
            "subject": "math",
            "exam_type": "ege",
            "kim_number": "6",
            "difficulty": 2,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    # difficulty 3: Vieta symmetric expression x1^2 + x2^2 or 1/x1 + 1/x2 or parameter
    mode = rng.choice(["squares", "vieta_param"])
    if mode == "squares":
        r1 = rng.randint(-7, 7)
        r2 = rng.randint(-7, 7)
        while r1 == r2 or r1 == 0 or r2 == 0:
            r1 = rng.randint(-7, 7)
            r2 = rng.randint(-7, 7)
        b = -(r1 + r2)
        c = r1 * r2
        expr = _quadratic_expr(1, b, c)
        ans_val = r1 * r1 + r2 * r2
        statement = f"Пусть `x₁` и `x₂` — корни уравнения `{expr} = 0`. Найдите значение выражения `x₁² + x₂²`."
        answer = str(ans_val)
        hints = [
            "Можно не находить сами корни отдельно — вырази `x₁² + x₂²` через сумму и произведение корней.",
            "Вспомни формулу квадрата суммы: `(x₁ + x₂)² = x₁² + 2x₁x₂ + x₂²`, значит `x₁² + x₂² = (x₁ + x₂)² − 2x₁x₂`.",
            f"По теореме Виета `x₁ + x₂ = {-b}` и `x₁x₂ = {c}`. Подставь аккуратно, следя за знаком `2x₁x₂`!",
        ]
        solution = (
            f"По теореме Виета: `x₁ + x₂ = {-b}`, `x₁x₂ = {c}`.\n"
            f"`x₁² + x₂² = (x₁ + x₂)² − 2x₁x₂ = ({-b})² − 2·({c}) = {(-b)**2} − ({2*c}) = {ans_val}`.\n"
            f"Ответ: **{answer}**."
        )
    else:
        # x^2 - 2px + q = 0 has a single root => D = 0
        p = rng.randint(2, 9) * rng.choice([-1, 1])
        # (x - p)^2 = 0 => b = -2p, c = p^2
        # ask for positive parameter k in x^2 + kx + p^2 = 0 having single root
        c = p * p
        ans_val = 2 * abs(p)
        statement = f"При каком **положительном** значении параметра `k` уравнение `x² + kx + {c} = 0` имеет ровно один корень?"
        answer = str(ans_val)
        hints = [
            "Вспомни условие, при котором квадратное уравнение имеет ровно один корень.",
            "Квадратное уравнение имеет один корень, когда дискриминант `D = b² − 4ac = 0`.",
            f"Составь уравнение `k² − 4·1·{c} = 0`, найди оба значения `k` и выбери положительное.",
        ]
        solution = (
            f"Один корень бывает при `D = 0`: `k² − 4·{c} = 0` ⇒ `k² = {4 * c}` ⇒ `k = ±{ans_val}`.\n"
            f"По условию нужно положительное значение: `k = {ans_val}`.\n"
            f"Ответ: **{answer}**."
        )
    return {
        "topic_id": "math-1",
        "subject": "math",
        "exam_type": "ege",
        "kim_number": "12",
        "difficulty": 3,
        "statement_md": statement,
        "answer": answer,
        "solution_md": solution,
        "hints": hints,
        "source": "generated",
        "license": "own",
        "is_active": True,
    }


# ---------------------------------------------------------------------------
# math-2: Производная и точки экстремума
# ---------------------------------------------------------------------------

def _gen_math2(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        a = rng.choice([1, 2, 3])
        x0 = rng.randint(-4, 5)
        b = -2 * a * x0
        c = rng.randint(-9, 9)
        expr = _quadratic_expr(a, b, c)
        kind = rng.choice(["ext", "val"])
        if kind == "ext":
            statement = f"Найдите точку экстремума функции `y = {expr}`."
            answer = str(x0)
            hints = [
                "Чтобы найти точку экстремума, сначала вычисли производную функции `y'`.",
                f"Производная от `{a}x²` равна `{2*a}x`, производная от константы равна `0`.",
                "Приравняй `y' = 0`, реши линейное уравнение и проверь, что производная меняет знак.",
            ]
            solution = (
                f"`y' = {_fmt_term(2*a, 'x', True)}{_fmt_term(b, '', False)}`.\n"
                f"Решаем `y' = 0`: `{2*a}x = {-b}` ⇒ `x = {x0}`.\n"
                f"Так как `a = {a} > 0`, слева `y' < 0`, справа `y' > 0` — это точка минимума.\n"
                f"Ответ: **{answer}**."
            )
        else:
            xp = rng.randint(-3, 4)
            yp_val = 2 * a * xp + b
            statement = f"Найдите значение производной функции `f(x) = {expr}` в точке `x₀ = {xp}`."
            answer = str(yp_val)
            hints = [
                "Не подставляй `x₀` сразу в саму функцию — сначала найди формулу производной `f'(x)`.",
                "Пользуйся правилом `(xⁿ)' = n·xⁿ⁻¹`, а производная константы равна `0`.",
                f"После нахождения `f'(x) = {2*a}x {'+' if b>=0 else '-'} {abs(b)}` подставь `x = {xp}` и проверь знак.",
            ]
            solution = (
                f"`f'(x) = {2*a}x {_fmt_term(b, '', False)}`.\n"
                f"Подставляем `x₀ = {xp}`: `f'({xp}) = {2*a}·({xp}) + ({b}) = {yp_val}`.\n"
                f"Ответ: **{answer}**."
            )
        return {
            "topic_id": "math-2",
            "subject": "math",
            "exam_type": "ege",
            "kim_number": "8",
            "difficulty": 1,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    if difficulty == 2:
        # Cubic: f'(x) = 3(x - r1)(x - r2) => r1 < r2; local max at r1, local min at r2
        r1 = rng.randint(-5, 3)
        r2 = r1 + rng.choice([2, 4])
        # f'(x) = 3x^2 - 3(r1+r2)x + 3*r1*r2
        # To keep integer coefficients in f(x): require (r1+r2) even (guaranteed by +2 or +4!)
        k = rng.choice([1, 2])  # lead coef of f(x) = k*x^3 + ...
        coef_x3 = k
        coef_x2 = -3 * k * (r1 + r2) // 2
        coef_x1 = 3 * k * r1 * r2
        c = rng.randint(-7, 7)
        expr = f"{_fmt_term(coef_x3, 'x³', True)}{_fmt_term(coef_x2, 'x²')}{_fmt_term(coef_x1, 'x')}{_fmt_term(c, '')}"
        ask = rng.choice(["max", "min"])
        if ask == "max":
            statement = f"Найдите точку **максимума** функции `y = {expr}`."
            answer = str(r1)
            sign_hint = "В точке максимума производная меняет знак с **плюса на минус**."
        else:
            statement = f"Найдите точку **минимума** функции `y = {expr}`."
            answer = str(r2)
            sign_hint = "В точке минимума производная меняет знак с **минуса на плюс**."
        hints = [
            "Найди производную `y'` и приравняй её к нулю, чтобы получить критические точки.",
            f"Производная будет квадратным трёхчленом с коэффициентом `{3*k}` при `x²` — удобно вынести `{3*k}` за скобки.",
            f"Убедись, что не перепутал точки максимума и минимума: {sign_hint}",
        ]
        solution = (
            f"Находим производную: `y' = {3*k}x² {_fmt_term(2*coef_x2, 'x')}{_fmt_term(coef_x1, '')} = {3*k}(x − ({r1}))(x − ({r2}))`.\n"
            f"Знаки `y'` на числовой прямой: `+` на `(-∞; {r1})`, `−` на `({r1}; {r2})`, `+` на `({r2}; +∞)`.\n"
            f"Точка максимума: `{r1}`, точка минимума: `{r2}`.\n"
            f"Ответ: **{answer}**."
        )
        return {
            "topic_id": "math-2",
            "subject": "math",
            "exam_type": "ege",
            "kim_number": "12",
            "difficulty": 2,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    # difficulty 3: min/max value of cubic on a closed segment [L, R]
    r1 = rng.randint(-2, 1)
    r2 = r1 + 2
    coef_x3 = 1
    coef_x2 = -3 * (r1 + r2) // 2
    coef_x1 = 3 * r1 * r2
    c = rng.randint(-5, 5)
    L = r1 - 1
    R = r2 + 1
    expr = f"{_fmt_term(coef_x3, 'x³', True)}{_fmt_term(coef_x2, 'x²')}{_fmt_term(coef_x1, 'x')}{_fmt_term(c, '')}"

    def f(x: int) -> int:
        return coef_x3 * x**3 + coef_x2 * x**2 + coef_x1 * x + c

    candidates = [L, r1, r2, R]
    ask = rng.choice(["max_val", "min_val"])
    if ask == "max_val":
        ans_val = max(f(x) for x in candidates)
        statement = f"Найдите **наибольшее значение** функции `y = {expr}` на отрезке `[{L}; {R}]`."
    else:
        ans_val = min(f(x) for x in candidates)
        statement = f"Найдите **наименьшее значение** функции `y = {expr}` на отрезке `[{L}; {R}]`."
    answer = str(ans_val)
    hints = [
        "Не забудь: на замкнутом отрезке наибольшее/наименьшее значение достигается либо в критических точках внутри отрезка, либо **на его концах**!",
        f"Найди производную `y'`, реши `y' = 0` и отбери корни, которые принадлежат отрезку `[{L}; {R}]`.",
        f"Вычисли значение `y(x)` (исходной функции, НЕ производной!) в точках `{L}`, `{R}` и найденных критических точках, затем выбери нужное.",
    ]
    vals_str = ", ".join(f"y({x}) = {f(x)}" for x in candidates)
    solution = (
        f"Находим производную: `y' = 3x² {_fmt_term(2*coef_x2, 'x')}{_fmt_term(coef_x1, '')} = 3(x − ({r1}))(x − ({r2}))`.\n"
        f"Обе критические точки `{r1}` и `{r2}` лежат внутри отрезка `[{L}; {R}]`.\n"
        f"Вычисляем значения функции: {vals_str}.\n"
        f"Ответ: **{answer}**."
    )
    return {
        "topic_id": "math-2",
        "subject": "math",
        "exam_type": "ege",
        "kim_number": "12",
        "difficulty": 3,
        "statement_md": statement,
        "answer": answer,
        "solution_md": solution,
        "hints": hints,
        "source": "generated",
        "license": "own",
        "is_active": True,
    }


# ---------------------------------------------------------------------------
# inf-1: Циклы Python и ловушки range()
# ---------------------------------------------------------------------------

def _gen_inf1(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        start = rng.randint(1, 5)
        stop = start + rng.randint(4, 7)
        step = rng.choice([1, 2])
        s = 0
        vals = list(range(start, stop, step))
        for i in vals:
            s += i
        code = f"s = 0\nfor i in range({start}, {stop}, {step}):\n    s += i\nprint(s)"
        statement = f"Что выведет следующая программа на Python?\n\n```python\n{code}\n```"
        answer = str(s)
        hints = [
            f"Помни главную ловушку `range(start, stop, step)`: правая граница `{stop}` **не включается**!",
            f"Выпиши по порядку все значения переменной `i`, начиная с `{start}` с шагом `{step}`, пока `i < {stop}`.",
            "Сложи выписанные значения — это и будет итоговое `s`.",
        ]
        solution = (
            f"`range({start}, {stop}, {step})` генерирует последовательность `{vals}` (число `{stop}` не входит).\n"
            f"Сумма: `{' + '.join(str(v) for v in vals)} = {s}`.\n"
            f"Ответ: **{answer}**."
        )
        return {
            "topic_id": "inf-1",
            "subject": "inf",
            "exam_type": "ege",
            "kim_number": "6",
            "difficulty": 1,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    if difficulty == 2:
        start = rng.randint(2, 6)
        stop = start + rng.randint(7, 12)
        mod_val = rng.choice([2, 3])
        rem_target = rng.randint(0, mod_val - 1)
        count = 0
        total = 0
        matched = []
        for i in range(start, stop):
            if i % mod_val == rem_target:
                count += 1
                total += i
                matched.append(i)
        ask = rng.choice(["sum", "count"])
        if ask == "sum":
            code = f"s = 0\nfor i in range({start}, {stop}):\n    if i % {mod_val} == {rem_target}:\n        s += i\nprint(s)"
            answer = str(total)
            result_desc = f"сумма `s = {total}`"
        else:
            code = f"k = 0\nfor i in range({start}, {stop}):\n    if i % {mod_val} == {rem_target}:\n        k += 1\nprint(k)"
            answer = str(count)
            result_desc = f"количество `k = {count}`"
        statement = f"Какое число выведет программа?\n\n```python\n{code}\n```"
        hints = [
            f"Проверь диапазон: `range({start}, {stop})` перебирает целые числа от `{start}` до `{stop - 1}` включительно.",
            f"Оператор `%` возвращает **остаток** от деления на `{mod_val}`. Выпиши числа из диапазона, дающие остаток `{rem_target}`.",
            "Внимательно посмотри на строку накопления: программа считает сумму (`+= i`) или количество (`+= 1`)?",
        ]
        solution = (
            f"Из диапазона `[{start}; {stop - 1}]` условию `i % {mod_val} == {rem_target}` удовлетворяют числа: `{matched}`.\n"
            f"В итоге программа выведет {result_desc}.\n"
            f"Ответ: **{answer}**."
        )
        return {
            "topic_id": "inf-1",
            "subject": "inf",
            "exam_type": "ege",
            "kim_number": "12",
            "difficulty": 2,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    # difficulty 3: nested loop or negative step with break/while
    mode = rng.choice(["nested", "while_div"])
    if mode == "nested":
        n = rng.randint(4, 6)
        m = rng.randint(2, 4)
        s = 0
        rows = []
        for i in range(1, n):
            added = []
            for j in range(0, m):
                if (i + j) % 2 == 0:
                    s += 1
                    added.append(f"({i},{j})")
            if added:
                rows.append(", ".join(added))
        code = (
            f"cnt = 0\n"
            f"for i in range(1, {n}):\n"
            f"    for j in range({m}):\n"
            f"        if (i + j) % 2 == 0:\n"
            f"            cnt += 1\n"
            f"print(cnt)"
        )
        statement = f"Сколько раз выполнится `cnt += 1`? Запишите число, которое выведет программа:\n\n```python\n{code}\n```"
        answer = str(s)
        hints = [
            "Сделай таблицу трассировки: выпиши все значения `i` и все значения `j` (помни, `range(m)` начинается с `0` и заканчивается на `m - 1`).",
            f"Здесь `i ∈ [1; {n-1}]`, а `j ∈ [0; {m-1}]`.",
            "Для каждого `i` посчитай, сколько `j` дают чётную сумму `i + j`, и сложи результаты по строкам.",
        ]
        solution = (
            f"Подходящие пары `(i, j)` с чётной суммой `i + j`:\n"
            + "\n".join(f"- {r}" for r in rows)
            + f"\nВсего пар: `{s}`.\nОтвет: **{answer}**."
        )
    else:
        n = rng.randint(35, 140)
        d = rng.choice([2, 3])
        x = n
        steps = 0
        trace = []
        while x > 0:
            trace.append(f"`x = {x}` → `x // {d} = {x // d}`")
            x //= d
            steps += 1
        code = f"x = {n}\nk = 0\nwhile x > 0:\n    x = x // {d}\n    k += 1\nprint(k)"
        statement = f"Что выведет программа на Python?\n\n```python\n{code}\n```"
        answer = str(steps)
        hints = [
            f"Оператор `//` — это целочисленное деление без остатка (дробная часть просто отбрасывается).",
            f"Проследи шаги цикла в таблице: на каждом шаге `x` делится на `{d}` нацело, а `k` увеличивается на `1`.",
            "Не остановись слишком рано: цикл работает, пока `x > 0`, значит шаг с `x = 1 → 0` тоже учитывается!",
        ]
        solution = (
            "Трассировка цикла:\n"
            + "\n".join(f"{idx+1}. {line}" for idx, line in enumerate(trace))
            + f"\nПосле `{steps}` шагов `x = 0`, цикл завершается.\nОтвет: **{answer}**."
        )
    return {
        "topic_id": "inf-1",
        "subject": "inf",
        "exam_type": "ege",
        "kim_number": "12",
        "difficulty": 3,
        "statement_md": statement,
        "answer": answer,
        "solution_md": solution,
        "hints": hints,
        "source": "generated",
        "license": "own",
        "is_active": True,
    }


# ---------------------------------------------------------------------------
# inf-2: Системы счисления и перевод чисел
# ---------------------------------------------------------------------------

def _to_base(n: int, base: int) -> str:
    digits = "0123456789ABCDEF"
    if n == 0:
        return "0"
    out = []
    cur = n
    while cur > 0:
        out.append(digits[cur % base])
        cur //= base
    return "".join(reversed(out))


def _gen_inf2(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        mode = rng.choice(["dec_to_bin", "bin_to_dec"])
        if mode == "dec_to_bin":
            n = rng.randint(19, 95)
            ans = _to_base(n, 2)
            statement = f"Переведите десятичное число `{n}₁₀` в двоичную систему счисления. В ответе запишите только двоичное число (без основания)."
            answer = ans
            hints = [
                "Дели число на `2` с остатком, пока частное не станет равно `0`.",
                f"Первый шаг: `{n} = 2 · {n // 2} + {n % 2}`. Последний остаток станет **старшим** разрядом!",
                "Выпиши все полученные остатки в обратном порядке (снизу вверх).",
            ]
            steps_list = []
            cur = n
            while cur > 0:
                steps_list.append(f"`{cur} ÷ 2 = {cur // 2}` (ост. **{cur % 2}**)")
                cur //= 2
            solution = (
                "Последовательно делим на 2:\n"
                + "\n".join(f"- {s}" for s in steps_list)
                + f"\nЧитаем остатки снизу вверх: `{ans}`.\nОтвет: **{answer}**."
            )
        else:
            n = rng.randint(21, 110)
            b_str = _to_base(n, 2)
            statement = f"Переведите двоичное число `{b_str}₂` в десятичную систему счисления."
            answer = str(n)
            hints = [
                "Пронумеруй разряды двоичного числа **справа налево**, начиная с `0`.",
                f"Старшая единица стоит на позиции `{len(b_str) - 1}` и даёт вклад `2^{len(b_str) - 1} = {2 ** (len(b_str) - 1)}`.",
                "Сложи все степени двойки на тех позициях, где в числе стоит цифра `1`.",
            ]
            terms = [
                f"2^{len(b_str) - 1 - idx}"
                for idx, ch in enumerate(b_str)
                if ch == "1"
            ]
            solution = (
                f"Разложим `{b_str}₂` по степеням двойки: `{' + '.join(terms)} = {n}`.\n"
                f"Ответ: **{answer}**."
            )
        return {
            "topic_id": "inf-2",
            "subject": "inf",
            "exam_type": "ege",
            "kim_number": "10",
            "difficulty": 1,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    if difficulty == 2:
        mode = rng.choice(["base_to_dec", "count_ones"])
        if mode == "base_to_dec":
            base = rng.choice([3, 5, 7, 8, 16])
            n = rng.randint(45, 240)
            rep = _to_base(n, base)
            statement = f"Переведите число `{rep}` из системы счисления с основанием `{base}` в десятичную систему."
            answer = str(n)
            hints = [
                f"Разложи число по степеням основания `{base}`, начиная справа с нулевой степени `{base}⁰ = 1`.",
                "Если используются буквы (в 16-ричной системе), помни: `A = 10, B = 11, C = 12, D = 13, E = 14, F = 15`.",
                f"Умножь каждую цифру на `{base}^позиция` и аккуратно сложи все слагаемые.",
            ]
            digits = "0123456789ABCDEF"
            parts = []
            for idx, ch in enumerate(rep):
                pwr = len(rep) - 1 - idx
                val = digits.index(ch)
                parts.append(f"{val}·{base}^{pwr}")
            solution = (
                f"`{rep} ({base}) = {' + '.join(parts)} = {n}`.\n"
                f"Ответ: **{answer}**."
            )
        else:
            n = rng.randint(65, 255)
            b_str = _to_base(n, 2)
            ones = b_str.count("1")
            statement = f"Сколько **единиц** содержится в двоичной записи десятичного числа `{n}`?"
            answer = str(ones)
            hints = [
                "Представь число как сумму различных степеней двойки (`1, 2, 4, 8, 16, 32, 64, 128...`).",
                "Каждый раз вычитай самую большую степень двойки, которая не превышает остаток.",
                "Количество использованных степеней двойки и есть количество единиц в двоичной записи!",
            ]
            solution = (
                f"Переведём `{n}` в двоичную систему: `{n}₁₀ = {b_str}₂`.\n"
                f"Считаем количество цифр `1`: их ровно `{ones}`.\n"
                f"Ответ: **{answer}**."
            )
        return {
            "topic_id": "inf-2",
            "subject": "inf",
            "exam_type": "ege",
            "kim_number": "14",
            "difficulty": 2,
            "statement_md": statement,
            "answer": answer,
            "solution_md": solution,
            "hints": hints,
            "source": "generated",
            "license": "own",
            "is_active": True,
        }

    # difficulty 3: classic ЕГЭ №14 style expression: a^p + b^q - c in base k
    base = rng.choice([2, 3, 5])
    if base == 2:
        p = rng.randint(8, 14)
        q = rng.randint(4, p - 2)
        c = rng.randint(2, 15)
        val = (2 ** p) + (2 ** q) - c
        expr_text = f"2^{p} + 2^{q} − {c}"
    elif base == 3:
        p = rng.randint(6, 9)
        q = rng.randint(3, p - 2)
        c = rng.randint(3, 18)
        val = (3 ** p) + (3 ** q) - c
        expr_text = f"3^{p} + 3^{q} − {c}"
    else:
        p = rng.randint(5, 7)
        q = rng.randint(2, p - 2)
        c = rng.randint(5, 22)
        val = (5 ** p) + (5 ** q) - c
        expr_text = f"5^{p} + 5^{q} − {c}"
    target_digit = str(base - 1)
    rep = _to_base(val, base)
    ans_count = rep.count(target_digit)
    statement = (
        f"Значение арифметического выражения `{expr_text}` записали в системе счисления с основанием `{base}`. "
        f"Сколько цифр `{target_digit}` содержится в этой записи?"
    )
    answer = str(ans_count)
    hints = [
        f"В системе с основанием `{base}` вычитание `base^q − c` удобно анализировать через заём разряда — там появляется цепочка цифр `{target_digit}`!",
        f"Если пересчитаешь выражение точно, выпиши его в системе с основанием `{base}` (или проверь в Python циклом `while x > 0: x % {base}, x //= {base}`).",
        f"Внимательно посчитай именно количество цифр **`{target_digit}`**, а не нулей или единиц.",
    ]
    solution = (
        f"Вычислим значение: `{expr_text} = {val}`.\n"
        f"В системе счисления с основанием `{base}` это `{rep}`.\n"
        f"Количество цифр `{target_digit}` в записи: `{ans_count}`.\n"
        f"Ответ: **{answer}**."
    )
    return {
        "topic_id": "inf-2",
        "subject": "inf",
        "exam_type": "ege",
        "kim_number": "14",
        "difficulty": 3,
        "statement_md": statement,
        "answer": answer,
        "solution_md": solution,
        "hints": hints,
        "source": "generated",
        "license": "own",
        "is_active": True,
    }


def _attach_generator_meta(item: dict[str, Any], topic_id: str, difficulty: int, seed: int | None) -> dict[str, Any]:
    from app.content_governance import (
        DEFAULT_PREVIEW_CHANNELS,
        compute_norm_hash,
        compute_raw_hash,
        compute_structural_family_id,
        infer_answer_type,
    )

    stmt = str(item.get("statement_md") or "")
    ans = str(item.get("answer") or "")
    item["origin"] = item.get("origin") or "internal_template"
    item["source"] = item["origin"]
    item["license"] = item.get("license") if item.get("license") not in (None, "", "own", "internal_template") else "unverified"
    item["rights_status"] = "unknown"
    item["review_status"] = "draft"
    item["subject_review_status"] = "draft"
    item["editorial_review_status"] = "draft"
    item["audio_review_status"] = "draft"
    item["commercial_publish_allowed"] = False
    item["external_ai_allowed"] = False
    item["publish_status"] = "staged"
    item["territory"] = "unknown"
    item["term_type"] = "unknown"
    item["allowed_channels"] = list(DEFAULT_PREVIEW_CHANNELS)
    item["family_id"] = item.get("family_id") or compute_structural_family_id(topic_id, stmt)
    item["template_version"] = item.get("template_version") or "2026.2"
    item["seed_value"] = seed
    item["raw_hash"] = compute_raw_hash(stmt)
    item["norm_hash"] = compute_norm_hash(stmt)
    item["answer_type"] = item.get("answer_type") or infer_answer_type(stmt, ans)
    item["is_active"] = True
    return item


def _dispatch_generate(topic_id: str, difficulty: int, rng: random.Random) -> dict[str, Any]:
    if topic_id == "math-1":
        return _gen_math1(difficulty, rng)
    if topic_id == "math-2":
        return _gen_math2(difficulty, rng)
    if topic_id == "inf-1":
        return _gen_inf1(difficulty, rng)
    if topic_id == "inf-2":
        return _gen_inf2(difficulty, rng)
    from app.generators_extra import EXTRA_GENERATORS

    extra = EXTRA_GENERATORS.get(topic_id)
    if extra is not None:
        return extra(difficulty, rng)
    from app.generators_more import MORE_GENERATORS

    more = MORE_GENERATORS.get(topic_id)
    if more is not None:
        return more(difficulty, rng)
    from app.generators_kim32 import KIM32_GENERATORS

    kim32 = KIM32_GENERATORS.get(topic_id)
    if kim32 is not None:
        return kim32(difficulty, rng)
    from app.generators_kim40 import KIM40_GENERATORS

    kim40 = KIM40_GENERATORS.get(topic_id)
    if kim40 is not None:
        return kim40(difficulty, rng)
    from app.generators_kim44 import KIM44_GENERATORS

    kim44 = KIM44_GENERATORS.get(topic_id)
    if kim44 is not None:
        return kim44(difficulty, rng)
    from app.generators_kim48 import KIM48_GENERATORS

    kim48 = KIM48_GENERATORS.get(topic_id)
    if kim48 is not None:
        return kim48(difficulty, rng)
    from app.generators_kim52 import KIM52_GENERATORS

    kim52 = KIM52_GENERATORS.get(topic_id)
    if kim52 is not None:
        return kim52(difficulty, rng)
    raise ValueError(f"Unknown topic_id: {topic_id}")


def generate_task(
    topic_id: str,
    difficulty: int,
    seed: int | None = None,
    exclude_family_ids: set[str] | None = None,
) -> dict[str, Any]:
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    from app.content_governance import compute_structural_family_id
    from app.generators_subfamilies import CONTROL_EXTRA_FAMILIES, SUBFAMILY_GENERATORS

    sub = SUBFAMILY_GENERATORS.get((topic_id, difficulty))
    if sub is not None and rng.randint(0, 1) == 1:
        item = sub(rng)
    else:
        item = _dispatch_generate(topic_id, difficulty, rng)

    if exclude_family_ids:
        fid = compute_structural_family_id(topic_id, item.get("statement_md"))
        cx = CONTROL_EXTRA_FAMILIES.get((topic_id, difficulty))
        if fid in exclude_family_ids and cx is not None:
            item = cx(rng)

    return _attach_generator_meta(item, topic_id, difficulty, seed)


def generate_batch_for_topic(
    topic_id: str,
    counts: dict[int, int] | None = None,
    seed_prefix: int | None = None,
    exclude_family_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    counts = counts or {1: 5, 2: 4, 3: 3}
    tasks: list[dict[str, Any]] = []
    seen: set[str] = set()
    attempt_counter = 0
    for diff, needed in counts.items():
        produced = 0
        # Preserve published seeds, but give each level its own retry budget.
        stop_at = attempt_counter + needed * 30
        while produced < needed and attempt_counter < stop_at:
            attempt_counter += 1
            seed = None if seed_prefix is None else (seed_prefix * 1000 + diff * 100 + attempt_counter)
            item = generate_task(topic_id, diff, seed=seed, exclude_family_ids=exclude_family_ids)
            key = item["statement_md"]
            if key in seen:
                continue
            seen.add(key)
            tasks.append(item)
            produced += 1
    return tasks
