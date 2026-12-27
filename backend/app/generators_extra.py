from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction
from typing import Any, Callable


def _fmt_decimal(val: Fraction | float | int) -> str:
    if isinstance(val, Fraction):
        if val.denominator == 1:
            return str(val.numerator)
        f = float(val)
    elif isinstance(val, int):
        return str(val)
    else:
        f = float(val)
    if f.is_integer():
        return str(int(f))
    return f"{f:.6f}".rstrip("0").rstrip(".")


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


def _fmt_linear(a: int, b: int, var: str = "x") -> str:
    if a == 1:
        lead = var
    elif a == -1:
        lead = f"-{var}"
    else:
        lead = f"{a}{var}"
    if b == 0:
        return lead
    sign = "+" if b > 0 else "−"
    return f"{lead} {sign} {abs(b)}"


_PYTHAG_TRIPLES = [
    (3, 4, 5),
    (5, 12, 13),
    (8, 15, 17),
    (7, 24, 25),
    (9, 40, 41),
    (20, 21, 29),
]


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-3 (Логарифмические и показательные уравнения)
# ---------------------------------------------------------------------------

def _gen_math3(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        mode = rng.choice(["exp_same", "log_basic"])
        if mode == "exp_same":
            base = rng.choice([2, 3, 5, 7])
            p = rng.randint(-8, 8)
            while p == 0:
                p = rng.randint(-8, 8)
            q = rng.randint(1, 5) if base > 3 else rng.randint(2, 7)
            rhs = base ** q
            ans = q - p
            exp_str = f"x + {p}" if p > 0 else f"x − {abs(p)}"
            statement = f"Решите показательное уравнение `{base}^({exp_str}) = {rhs}`."
            hints = [
                f"Попробуй представить правую часть `{rhs}` в виде степени с основанием `{base}`.",
                f"Раздели `{rhs}` на `{base}` несколько раз, чтобы найти показатель степени в правой части.",
                "Когда основания слева и справа совпадут, приравняй показатели и проверь знак при переносе числа.",
            ]
            solution = (
                f"Представим правую часть как степень: `{rhs} = {base}^{q}`.\n"
                f"Приравниваем показатели: `{exp_str} = {q}` ⇒ `x = {ans}`.\n"
                f"Ответ: **{ans}**."
            )
        else:
            base = rng.choice([2, 3, 4, 5])
            k = rng.randint(1, 3) if base >= 4 else rng.randint(2, 4)
            p = rng.randint(-12, 15)
            while p == 0:
                p = rng.randint(-12, 15)
            rhs_val = base ** k
            ans = rhs_val - p
            inner = f"x + {p}" if p > 0 else f"x − {abs(p)}"
            statement = f"Решите логарифмическое уравнение `log_{base}({inner}) = {k}`."
            hints = [
                "Вспомни определение логарифма: `log_a(b) = c` означает, что `b = a^c`.",
                f"Обязательно зафиксируй ОДЗ: аргумент логарифма `{inner}` должен быть строго больше нуля.",
                f"Приравняй `{inner}` к `{base}^{k}`, реши линейное уравнение и убедись, что корень проходит по ОДЗ.",
            ]
            solution = (
                f"ОДЗ: `{inner} > 0`.\n"
                f"По определению логарифма: `{inner} = {base}^{k} = {rhs_val}` ⇒ `x = {ans}`.\n"
                f"Проверка ОДЗ: `({ans}) + ({p}) = {rhs_val} > 0` — подходит.\n"
                f"Ответ: **{ans}**."
            )
        return _task("math-3", "math", "ege", "6, 7", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        mode = rng.choice(["exp_frac", "log_both"])
        if mode == "exp_frac":
            base = rng.choice([2, 3, 5])
            s = rng.randint(-7, 7)
            t = rng.randint(1, 5)
            rhs = base ** t
            ans = -t - s
            exp_str = f"x + {s}" if s > 0 else (f"x − {abs(s)}" if s < 0 else "x")
            statement = f"Решите уравнение `(1/{base})^({exp_str}) = {rhs}`."
            hints = [
                f"Заметь, что дробь `1/{base}` можно записать как отрицательную степень: `{base}^(-1)`.",
                f"Правую часть `{rhs}` также вырази как степень с основанием `{base}`.",
                f"После перехода к общему основанию `{base}` не потеряй минус перед всей скобкой `({exp_str})`!",
            ]
            solution = (
                f"Перейдём к основанию `{base}`: `({base}^(-1))^({exp_str}) = {base}^{t}`, "
                f"то есть `{base}^(-({exp_str})) = {base}^{t}`.\n"
                f"Приравниваем показатели: `-({exp_str}) = {t}` ⇒ `{exp_str} = -{t}` ⇒ `x = {ans}`.\n"
                f"Ответ: **{ans}**."
            )
        else:
            base = rng.choice([2, 3, 5, 7])
            x0 = rng.randint(-2, 9)
            a1 = rng.choice([2, 3, 4])
            a2 = rng.choice([1, 2, 3])
            while a1 == a2:
                a2 = rng.choice([1, 2, 3])
            val = rng.randint(5, 20)
            b1 = val - a1 * x0
            b2 = val - a2 * x0
            left_s = _fmt_linear(a1, b1)
            right_s = _fmt_linear(a2, b2)
            statement = f"Решите уравнение `log_{base}({left_s}) = log_{base}({right_s})`."
            hints = [
                "Основания логарифмов уже одинаковы — можно приравнять их аргументы, но НЕ забудь про ОДЗ!",
                f"Запиши условие: `{left_s} > 0` и `{right_s} > 0`.",
                "Реши получившееся линейное уравнение и подставь найденный `x` обратно в оба выражения под логарифмом.",
            ]
            solution = (
                f"ОДЗ: `{left_s} > 0` и `{right_s} > 0`.\n"
                f"Приравниваем аргументы: `{left_s} = {right_s}` ⇒ `{a1 - a2}x = {b2 - b1}` ⇒ `x = {x0}`.\n"
                f"Проверка ОДЗ: оба аргумента равны `{val} > 0`.\n"
                f"Ответ: **{x0}**."
            )
            ans = x0
        return _task("math-3", "math", "ege", "6, 7", 2, statement, str(ans), solution, hints)

    # difficulty 3: substitution t = base^x or log equation with quadratic argument
    mode = rng.choice(["exp_quad", "log_quad"])
    if mode == "exp_quad":
        base = rng.choice([2, 3])
        u = rng.randint(0, 3)
        v = u + rng.randint(1, 3)
        t1, t2 = base ** u, base ** v
        s_t = t1 + t2
        p_t = t1 * t2
        ask = rng.choice(["both", "larger", "sum"])
        if ask == "both":
            statement = (
                f"Решите уравнение `{base}^(2x) − {s_t}·{base}^x + {p_t} = 0`. "
                "Если корней несколько, запишите их через точку с запятой."
            )
            ans_str = f"{u}; {v}"
        elif ask == "larger":
            statement = f"Найдите **больший** корень уравнения `{base}^(2x) − {s_t}·{base}^x + {p_t} = 0`."
            ans_str = str(v)
        else:
            statement = f"Найдите **сумму** корней уравнения `{base}^(2x) − {s_t}·{base}^x + {p_t} = 0`."
            ans_str = str(u + v)
        hints = [
            f"Сделай замену `t = {base}^x`. Помни ограничение: `t > 0`!",
            f"Уравнение превратится в квадратное: `t² − {s_t}t + {p_t} = 0`.",
            f"Найди оба положительных корня `t`, затем выполни обратную замену `{base}^x = t` и внимательно прочти вопрос задачи.",
        ]
        solution = (
            f"Замена `t = {base}^x` (`t > 0`): `t² − {s_t}t + {p_t} = 0`.\n"
            f"По теореме Виета корни: `t₁ = {t1}`, `t₂ = {t2}` (оба `> 0`).\n"
            f"Обратная замена: `{base}^x = {t1}` ⇒ `x₁ = {u}`; `{base}^x = {t2}` ⇒ `x₂ = {v}`.\n"
            f"Ответ: **{ans_str}**."
        )
    else:
        base = rng.choice([2, 3, 5])
        k = 2 if base <= 3 else 1
        rhs_val = base ** k
        # x^2 + b*x + c = rhs_val => (x - r1)(x - r2) = 0
        r1 = rng.randint(-6, 4)
        r2 = r1 + rng.randint(2, 6)
        b = -(r1 + r2)
        c_free = r1 * r2 + rhs_val
        poly_parts = ["x²"]
        if b > 0:
            poly_parts.append(f"+ {b}x")
        elif b < 0:
            poly_parts.append(f"− {abs(b)}x")
        if c_free > 0:
            poly_parts.append(f"+ {c_free}")
        elif c_free < 0:
            poly_parts.append(f"− {abs(c_free)}")
        poly_str = " ".join(poly_parts)
        ask = rng.choice(["smaller", "larger"])
        ans_val = r1 if ask == "smaller" else r2
        label = "меньший" if ask == "smaller" else "больший"
        statement = f"Решите уравнение `log_{base}({poly_str}) = {k}`. В ответе укажите **{label}** корень."
        ans_str = str(ans_val)
        hints = [
            f"По определению логарифма приравняй квадратный трёхчлен к `{base}^{k} = {rhs_val}`.",
            "Перенеси число из правой части влево, чтобы получить квадратное уравнение вида `x² + px + q = 0`.",
            f"Поскольку `{rhs_val} > 0`, оба найденных корня автоматически дают положительный аргумент логарифма. Выбери {label} корень!",
        ]
        b_s = f" + {b}x" if b > 0 else (f" − {abs(b)}x" if b < 0 else "")
        c_r = r1 * r2
        c_rs = f" + {c_r}" if c_r > 0 else (f" − {abs(c_r)}" if c_r < 0 else "")
        solution = (
            f"По определению логарифма: `{poly_str} = {base}^{k} = {rhs_val}`.\n"
            f"Приводим к виду `x²{b_s}{c_rs} = 0`.\n"
            f"Корни: `x₁ = {r1}`, `x₂ = {r2}`. Для обоих аргумент равен `{rhs_val} > 0`.\n"
            f"Выбираем {label}: **{ans_str}**."
        )
    return _task("math-3", "math", "ege", "6, 7", 3, statement, ans_str, solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-4 (Планиметрия и теорема Пифагора)
# ---------------------------------------------------------------------------

def _gen_math4(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        a0, b0, c0 = rng.choice(_PYTHAG_TRIPLES[:5])
        k = rng.randint(1, 7)
        a, b, c = a0 * k, b0 * k, c0 * k
        if rng.random() < 0.5:
            a, b = b, a
        mode = rng.choice(["hyp", "leg"])
        if mode == "hyp":
            statement = f"В прямоугольном треугольнике катеты равны `{a}` и `{b}`. Найдите гипотенузу."
            ans = c
            hints = [
                "Примени теорему Пифагора: квадрат гипотенузы равен сумме квадратов катетов (`c² = a² + b²`).",
                f"Вычисли `{a}² + {b}²` или проверь, не является ли это увеличенной пифагоровой тройкой!",
                f"Извлеки квадратный корень из `{a*a + b*b}`.",
            ]
            solution = (
                f"По теореме Пифагора: `c² = {a}² + {b}² = {a*a} + {b*b} = {c*c}`.\n"
                f"Отсюда `c = {c}`.\n"
                f"Ответ: **{ans}**."
            )
        else:
            statement = f"В прямоугольном треугольнике гипотенуза равна `{c}`, а один из катетов равен `{a}`. Найдите второй катет."
            ans = b
            hints = [
                "В теореме Пифагора `c² = a² + b²` нужно выразить неизвестный катет через вычитание.",
                f"Удобно использовать разность квадратов: `b² = {c}² − {a}² = ({c} − {a})({c} + {a})`.",
                "Извлеки квадратный корень из результата — длина катета положительна.",
            ]
            solution = (
                f"По теореме Пифагора: `b² = {c}² − {a}² = ({c - a})·({c + a}) = {b*b}`.\n"
                f"Отсюда `b = {b}`.\n"
                f"Ответ: **{ans}**."
            )
        return _task("math-4", "math", "ege", "1", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        a0, b0, c0 = rng.choice(_PYTHAG_TRIPLES[:4])
        k = rng.randint(1, 5)
        a, b, c = a0 * k, b0 * k, c0 * k
        mode = rng.choice(["rhombus_area", "isosceles_area", "rect_diag"])
        if mode == "rhombus_area":
            d1 = 2 * a
            d2 = 2 * b
            area = d1 * d2 // 2
            statement = f"Диагонали ромба равны `{d1}` и `{d2}`. Найдите сторону ромба." if rng.random() < 0.5 else f"Сторона ромба равна `{c}`, а одна из диагоналей равна `{d1}`. Найдите площадь ромба."
            if "Найдите сторону" in statement:
                ans = c
                hints = [
                    "Диагонали ромба пересекаются под прямым углом и делятся точкой пересечения пополам!",
                    f"Половины диагоналей равны `{a}` и `{b}` — они образуют катеты прямоугольного треугольника.",
                    "Найди гипотенузу по теореме Пифагора — это и есть сторона ромба.",
                ]
                solution = (
                    f"Половины диагоналей равны `{a}` и `{b}`. Так как диагонали перпендикулярны, "
                    f"сторона ромба `s = √({a}² + {b}²) = √{c*c} = {c}`.\n"
                    f"Ответ: **{ans}**."
                )
            else:
                ans = area
                hints = [
                    "Вспомни свойства ромба: диагонали перпендикулярны и делятся пополам.",
                    f"Половина известной диагонали равна `{a}`. Найди половину второй диагонали по теореме Пифагора.",
                    "Площадь ромба равна половине произведения диагоналей: `S = d₁·d₂ / 2`.",
                ]
                solution = (
                    f"Половина первой диагонали `{a}`, гипотенуза `{c}`.\n"
                    f"Половина второй диагонали: `√({c}² − {a}²) = {b}`, значит `d₂ = {d2}`.\n"
                    f"Площадь: `S = ({d1} · {d2}) / 2 = {area}`.\n"
                    f"Ответ: **{ans}**."
                )
        elif mode == "isosceles_area":
            base = 2 * a
            area = base * b // 2
            statement = f"Боковая сторона равнобедренного треугольника равна `{c}`, а основание равно `{base}`. Найдите площадь треугольника."
            ans = area
            hints = [
                "Проведи высоту к основанию — в равнобедренном треугольнике она совпадает с медианой.",
                f"Высота делит основание пополам (по `{a}`) и образует прямоугольный треугольник с гипотенузой `{c}`.",
                "Найди высоту по теореме Пифагора и подставь в формулу `S = (основание · высота) / 2`.",
            ]
            solution = (
                f"Половина основания равна `{a}`. Высота к основанию: `h = √({c}² − {a}²) = {b}`.\n"
                f"Площадь: `S = ({base} · {b}) / 2 = {area}`.\n"
                f"Ответ: **{ans}**."
            )
        else:
            area = a * b
            statement = f"Диагональ прямоугольника равна `{c}`, а одна из его сторон равна `{a}`. Найдите площадь прямоугольника."
            ans = area
            hints = [
                "Диагональ делит прямоугольник на два равных прямоугольных треугольника.",
                f"По теореме Пифагора найди вторую сторону: `b² = {c}² − {a}²`.",
                "Перемножь обе стороны прямоугольника.",
            ]
            solution = (
                f"Вторая сторона: `b = √({c}² − {a}²) = {b}`.\n"
                f"Площадь: `S = {a} · {b} = {area}`.\n"
                f"Ответ: **{ans}**."
            )
        return _task("math-4", "math", "ege", "1", 2, statement, str(ans), solution, hints)

    # difficulty 3: isosceles trapezoid area or inscribed circle radius in right triangle
    mode = rng.choice(["trap", "inradius"])
    if mode == "trap":
        a0, b0, c0 = rng.choice(_PYTHAG_TRIPLES[:4])
        k = rng.randint(1, 4)
        diff_half = a0 * k
        h = b0 * k
        leg = c0 * k
        top = rng.randint(3, 15)
        bottom = top + 2 * diff_half
        area = (top + bottom) * h // 2
        statement = (
            f"Основания равнобедренной трапеции равны `{top}` и `{bottom}`, а боковая сторона равна `{leg}`. "
            "Найдите площадь трапеции."
        )
        ans = area
        hints = [
            "Опусти две высоты из вершин верхнего основания на нижнее основание.",
            f"Отрезки по бокам внизу равны `(большее − меньшее) / 2 = ({bottom} − {top}) / 2 = {diff_half}`.",
            "Найди высоту по теореме Пифагора и вычисли площадь по формуле `S = (a + b) · h / 2`.",
        ]
        solution = (
            f"Боковой отрезок на нижнем основании: `({bottom} − {top}) / 2 = {diff_half}`.\n"
            f"Высота трапеции: `h = √({leg}² − {diff_half}²) = {h}`.\n"
            f"Площадь: `S = ({top} + {bottom}) · {h} / 2 = {area}`.\n"
            f"Ответ: **{ans}**."
        )
    else:
        a0, b0, c0 = rng.choice(_PYTHAG_TRIPLES[:4])
        k = rng.randint(1, 6)
        a, b, c = a0 * k, b0 * k, c0 * k
        r = (a + b - c) // 2
        statement = f"Катеты прямоугольного треугольника равны `{a}` и `{b}`. Найдите радиус вписанной в него окружности."
        ans = r
        hints = [
            f"Сначала найди гипотенузу `c` по теореме Пифагора.",
            "Для прямоугольного треугольника есть удобная формула: `r = (a + b − c) / 2`.",
            "Подставь оба катета и гипотенузу и проверь, что ответ получился положительным.",
        ]
        solution = (
            f"По теореме Пифагора гипотенуза `c = √({a}² + {b}²) = {c}`.\n"
            f"Радиус вписанной окружности: `r = ({a} + {b} − {c}) / 2 = {r}`.\n"
            f"Ответ: **{ans}**."
        )
    return _task("math-4", "math", "ege", "1", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-5 (Теория вероятностей)
# ---------------------------------------------------------------------------

def _gen_math5(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        total = rng.choice([20, 25, 40, 50, 100])
        bad = rng.randint(1, max(2, total // 4))
        while (bad * 1000) % total != 0:
            bad = rng.randint(1, max(2, total // 4))
        ask_good = rng.random() < 0.5
        if ask_good:
            fav = total - bad
            statement = (
                f"В школьном фотоархиве `{total}` оцифрованных слайдов; `{bad}` из них ещё не имеют цветовой метки. "
                "Найдите вероятность того, что случайно открытый слайд уже имеет цветовую метку."
            )
        else:
            fav = bad
            statement = (
                f"В тепличном лотке `{total}` подписанных капсул с семенами; `{bad}` из них не проросли. "
                "Найдите вероятность того, что случайно выбранная капсула окажется непроросшей."
            )
        ans_frac = Fraction(fav, total)
        ans_str = _fmt_decimal(ans_frac)
        hints = [
            "Классическая вероятность равна отношению числа благоприятных исходов к общему числу исходов: `P = m / n`.",
            "Проверь, требуется доля отмеченных/проросших объектов или противоположной группы (`total − bad`).",
            f"Вычисли отношение `{fav} / {total}` и переведи его в десятичную дробь.",
        ]
        solution = (
            f"Благоприятных исходов: `m = {fav}`, всего исходов: `n = {total}`.\n"
            f"Вероятность: `P = {fav} / {total} = {ans_str}`.\n"
            f"Ответ: **{ans_str}**."
        )
        return _task("math-5", "math", "ege", "4, 5", 1, statement, ans_str, solution, hints)

    if difficulty == 2:
        mode = rng.choice(["both_fail", "at_least_one"])
        p1_t = rng.randint(1, 5)
        p2_t = rng.randint(1, 5)
        while p1_t == p2_t:
            p2_t = rng.randint(1, 5)
        p1 = Fraction(p1_t, 10)
        p2 = Fraction(p2_t, 10)
        if mode == "both_fail":
            ans_frac = p1 * p2
            statement = (
                f"На метеостанции работают два независимых автономных буя с солнечным питанием. "
                f"Вероятность того, что за ночь сигнал о подзарядке отправит первый буй, равна `{_fmt_decimal(p1)}`, "
                f"второй — `{_fmt_decimal(p2)}`. Найдите вероятность того, что такой сигнал отправят **оба** буя."
            )
            hints = [
                "Сигналы буёв независимы, поэтому требуется вероятность одновременного наступления двух событий («И»).",
                "Для независимых событий вероятности перемножаются: `P(A ∩ B) = P(A) · P(B)`.",
                f"Перемножь `{_fmt_decimal(p1)}` и `{_fmt_decimal(p2)}` и проверь количество знаков после запятой.",
            ]
            solution = (
                f"События независимы: `P = {_fmt_decimal(p1)} · {_fmt_decimal(p2)} = {_fmt_decimal(ans_frac)}`.\n"
                f"Ответ: **{_fmt_decimal(ans_frac)}**."
            )
        else:
            q1 = 1 - p1
            q2 = 1 - p2
            ans_frac = 1 - q1 * q2
            statement = (
                f"В природном заповеднике два независимых акустических датчика отслеживают редкие звуки. "
                f"Вероятность фиксации сигнала первым датчиком равна `{_fmt_decimal(p1)}`, вторым — `{_fmt_decimal(p2)}`. "
                "Найдите вероятность того, что сигнал зафиксирует **хотя бы один** датчик."
            )
            hints = [
                "Событие «хотя бы один зафиксирует» удобнее найти через противоположное: «не зафиксирует ни один».",
                "Сначала найди вероятности пропуска для каждого датчика: `q₁ = 1 − P₁` и `q₂ = 1 − P₂`.",
                "Перемножь `q₁ · q₂` и вычти полученное число из `1`.",
            ]
            solution = (
                f"Вероятности пропуска: `q₁ = 1 − {_fmt_decimal(p1)} = {_fmt_decimal(q1)}`, "
                f"`q₂ = 1 − {_fmt_decimal(p2)} = {_fmt_decimal(q2)}`.\n"
                f"Оба пропустят сигнал с вероятностью `{_fmt_decimal(q1)} · {_fmt_decimal(q2)} = {_fmt_decimal(q1*q2)}`.\n"
                f"Хотя бы один зафиксирует: `1 − {_fmt_decimal(q1*q2)} = {_fmt_decimal(ans_frac)}`.\n"
                f"Ответ: **{_fmt_decimal(ans_frac)}**."
            )
        ans_str = _fmt_decimal(ans_frac)
        return _task("math-5", "math", "ege", "4, 5", 2, statement, ans_str, solution, hints)

    # difficulty 3: total probability (two 3D-printing labs)
    w1_t = rng.choice([2, 3, 4, 5, 6, 7, 8])
    w2_t = 10 - w1_t
    d1_t = rng.randint(1, 5)
    d2_t = rng.randint(1, 6)
    while d1_t == d2_t:
        d2_t = rng.randint(1, 6)
    w1, w2 = Fraction(w1_t, 10), Fraction(w2_t, 10)
    d1, d2 = Fraction(d1_t, 100), Fraction(d2_t, 100)
    ans_frac = w1 * d1 + w2 * d2
    ans_str = _fmt_decimal(ans_frac)
    statement = (
        f"Две учебные лаборатории 3D-печати распределяют заказы моделей: первая выполняет `{w1_t * 10}%` заданий, вторая — `{w2_t * 10}%`. "
        f"В первой лаборатории повторная калибровка требуется для `{d1_t}%` моделей, во второй — для `{d2_t}%`. "
        "Найдите вероятность того, что случайно выбранная модель потребует повторной калибровки."
    )
    hints = [
        "Модель может попасть на повторную калибровку из первой или из второй лаборатории — это полная вероятность.",
        f"Запиши проценты десятичными дробями: доли заказов `{_fmt_decimal(w1)}` и `{_fmt_decimal(w2)}`, доли калибровки `{_fmt_decimal(d1)}` и `{_fmt_decimal(d2)}`.",
        "Сложи произведения вкладов обеих лабораторий: `P = w₁·d₁ + w₂·d₂`.",
    ]
    solution = (
        f"По формуле полной вероятности:\n"
        f"`P = {_fmt_decimal(w1)}·{_fmt_decimal(d1)} + {_fmt_decimal(w2)}·{_fmt_decimal(d2)} = "
        f"{_fmt_decimal(w1*d1)} + {_fmt_decimal(w2*d2)} = {ans_str}`.\n"
        f"Ответ: **{ans_str}**."
    )
    return _task("math-5", "math", "ege", "4, 5", 3, statement, ans_str, solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-3 (Таблицы истинности и алгебра логики)
# ---------------------------------------------------------------------------

def _imp(a: int, b: int) -> int:
    return int((not a) or bool(b))


def _gen_inf3(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        x, y, z = rng.randint(0, 1), rng.randint(0, 1), rng.randint(0, 1)
        op1 = rng.choice(["and", "or"])
        neg_x = rng.choice([True, False])
        neg_z = rng.choice([True, False])
        vx = int(not x) if neg_x else x
        vz = int(not z) if neg_z else z
        sym_x = "¬x" if neg_x else "x"
        sym_z = "¬z" if neg_z else "z"
        sym_op1 = "∧" if op1 == "and" else "∨"
        sym_op2 = "∨" if op1 == "and" else "∧"
        part = (vx and y) if op1 == "and" else (vx or y)
        res = int(bool(part or vz)) if op1 == "and" else int(bool(part and vz))
        expr = f"({sym_x} {sym_op1} y) {sym_op2} {sym_z}"
        statement = f"Вычислите значение логического выражения `{expr}` при `x = {x}, y = {y}, z = {z}`. В ответе запишите `0` или `1`."
        hints = [
            "Соблюдай приоритет операций: сначала отрицание `¬`, затем действие в скобках, и только потом внешняя операция.",
            f"Подставь значения: `x = {x}`, `y = {y}`, `z = {z}` и отдельно найди `{sym_x}` и `{sym_z}`.",
            "Помни: `∧` (И) даёт `1` только когда оба операнда равны `1`, а `∨` (ИЛИ) даёт `1`, если хотя бы один равен `1`.",
        ]
        solution = (
            f"Подставляем `x={x}, y={y}, z={z}`:\n"
            f"`{sym_x} = {vx}`, `{sym_z} = {vz}`.\n"
            f"В скобках: `({vx} {sym_op1} {y}) = {int(bool(part))}`.\n"
            f"Итог: `{int(bool(part))} {sym_op2} {vz} = {res}`.\n"
            f"Ответ: **{res}**."
        )
        return _task("inf-3", "inf", "ege", "2", 1, statement, str(res), solution, hints)

    if difficulty == 2:
        templates = [
            ("((x → y) ∧ (y → z))", lambda x, y, z: int(bool(_imp(x, y) and _imp(y, z)))),
            ("((x ∨ y) → (¬z ∧ x))", lambda x, y, z: _imp(int(x or y), int((not z) and x))),
            ("((x ≡ y) ∨ (y ∧ ¬z))", lambda x, y, z: int(bool((x == y) or (y and not z)))),
            ("((x → z) ∨ (y ≡ ¬x))", lambda x, y, z: int(bool(_imp(x, z) or (y == int(not x))))),
            ("(¬(x ∧ y) ∧ (y → z))", lambda x, y, z: int(bool((not (x and y)) and _imp(y, z)))),
            ("((x ∧ ¬y) ∨ (y → z))", lambda x, y, z: int(bool((x and not y) or _imp(y, z)))),
        ]
        expr_tpl, fn = rng.choice(templates)
        # Randomize target value and optional variable negation for uniqueness
        target = rng.choice([0, 1])
        flip_z = rng.choice([False, True])
        if flip_z:
            expr = expr_tpl.replace("¬z", "ZTMP").replace("z", "¬z").replace("ZTMP", "z")
            eval_fn = lambda x, y, z, _fn=fn: _fn(x, y, 1 - z)
        else:
            expr = expr_tpl
            eval_fn = fn
        flip_y = rng.choice([False, True])
        if flip_y:
            expr = expr.replace("¬y", "YTMP").replace("y", "¬y").replace("YTMP", "y")
            base_fn = eval_fn
            eval_fn = lambda x, y, z, _fn=base_fn: _fn(x, 1 - y, z)
        count = sum(1 for x, y, z in itertools.product([0, 1], repeat=3) if eval_fn(x, y, z) == target)
        statement = (
            f"Сколько существует наборов логических переменных `(x, y, z)`, при которых выражение "
            f"`{expr}` принимает значение **`{target}`**?"
        )
        hints = [
            "Для 3 переменных в таблице истинности всего `2³ = 8` строк — это легко перебрать вручную или в Python!",
            "Помни формулу импликации: `a → b` ложна **только** в одном случае (`a = 1, b = 0`), то есть `(not a) or b`.",
            f"Аккуратно проверь все 8 троек `(x, y, z)` и посчитай именно те, где результат равен `{target}`.",
        ]
        solution = (
            f"Перебираем все `8` наборов `(x, y, z) ∈ {{0, 1}}³` для выражения `{expr}`.\n"
            f"Значение `{target}` достигается ровно на **{count}** наборах.\n"
            f"Ответ: **{count}**."
        )
        return _task("inf-3", "inf", "ege", "2", 2, statement, str(count), solution, hints)

    # difficulty 3: 4-variable formula
    templates4 = [
        ("((x → y) ∧ (y → z)) ∨ (w ≡ x)", lambda x, y, z, w: int(bool((_imp(x, y) and _imp(y, z)) or (w == x)))),
        ("((x ≡ w) → (y ∧ ¬z)) ∧ (x ∨ z)", lambda x, y, z, w: int(bool(_imp(int(x == w), int(y and not z)) and (x or z)))),
        ("((x ∨ y) → (z ≡ w)) ∧ ¬(y ∧ w)", lambda x, y, z, w: int(bool(_imp(int(x or y), int(z == w)) and not (y and w)))),
        ("((x → ¬y) ∧ (z → w)) ∨ (x ≡ z)", lambda x, y, z, w: int(bool((_imp(x, 1 - y) and _imp(z, w)) or (x == z)))),
        ("((x ∧ y) ∨ (y → z)) → (w ∧ ¬x)", lambda x, y, z, w: _imp(int((x and y) or _imp(y, z)), int(w and not x))),
    ]
    expr_tpl, fn = rng.choice(templates4)
    target = rng.choice([0, 1])
    flip_w = rng.choice([False, True])
    if flip_w:
        expr = expr_tpl.replace("¬w", "WTMP").replace("w", "¬w").replace("WTMP", "w")
        eval_fn = lambda x, y, z, w, _fn=fn: _fn(x, y, z, 1 - w)
    else:
        expr = expr_tpl
        eval_fn = fn
    flip_x = rng.choice([False, True])
    if flip_x:
        expr = expr.replace("¬x", "XTMP").replace("x", "¬x").replace("XTMP", "x")
        base_fn = eval_fn
        eval_fn = lambda x, y, z, w, _fn=base_fn: _fn(1 - x, y, z, w)
    count = sum(1 for x, y, z, w in itertools.product([0, 1], repeat=4) if eval_fn(x, y, z, w) == target)
    statement = (
        f"Для логического выражения `F = {expr}` перебрали все `16` наборов `(x, y, z, w)`. "
        f"На скольких наборах функция `F` равна **`{target}`**?"
    )
    hints = [
        "В таблице истинности для 4 переменных всего `16` строк — удобно переписать выражение как Python-условие (`<=` для импликации, `==` для `≡`).",
        "Проверь скобки и приоритет операций: `not` → `and` → `or` → `<=` (если заменяешь `→` на `<=`, бери части в скобки!).",
        f"Подсчитай точное количество строк с результатом `F = {target}` (если знаешь число строк с `F = {1 - target}`, ответ равен `16 − это число`).",
    ]
    solution = (
        f"Программно или разбором случаев проверяем все `16` наборов `(x, y, z, w) ∈ {{0,1}}⁴`.\n"
        f"Для `F = {expr}` значение `{target}` получается на **{count}** наборах.\n"
        f"Ответ: **{count}**."
    )
    return _task("inf-3", "inf", "ege", "2", 3, statement, str(count), solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-4 (Кодирование информации и объём данных)
# ---------------------------------------------------------------------------

def _gen_inf4(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        w = rng.choice([64, 128, 256, 512])
        h = rng.choice([64, 128, 256, 512])
        bits = rng.choice([4, 8, 16, 24])
        colors = 2 ** bits if bits <= 16 else 2 ** 24
        kb = (w * h * bits) // (8 * 1024)
        ask = rng.choice(["kb", "colors"])
        if ask == "kb" or bits == 24:
            statement = (
                f"Растровое изображение размером `{w} × {h}` пикселей кодируется с глубиной цвета `{bits}` бит на пиксель "
                "(без сжатия). Какой объём памяти в **килобайтах** оно занимает?"
            )
            ans = kb
            hints = [
                "Общий объём в битах равен `ширина · высота · глубина_цвета`.",
                "Чтобы перевести биты в байты, раздели на `8`, а байты в килобайты — раздели на `1024`.",
                f"Вычисли `({w} · {h} · {bits}) / 8192` — ответ будет целым числом!",
            ]
            solution = (
                f"`V = {w} · {h} · {bits} / (8 · 1024) = {kb}` Кбайт.\n"
                f"Ответ: **{ans}**."
            )
        else:
            statement = (
                f"Для хранения растрового изображения `{w} × {h}` пикселей отведено `{kb}` Кбайт памяти "
                "(без учёта заголовка). Какое **максимальное количество цветов** можно использовать в палитре?"
            )
            ans = colors
            hints = [
                "Сначала переведи объём памяти из килобайт в биты: умножь на `1024` и на `8`.",
                f"Раздели полученное число бит на количество пикселей `{w} · {h}`, чтобы найти глубину цвета `i`.",
                "Количество цветов в палитре связано с глубиной цвета формулой `N = 2^i`.",
            ]
            solution = (
                f"Глубина цвета: `i = ({kb} · 1024 · 8) / ({w} · {h}) = {bits}` бит.\n"
                f"Максимальное число цветов: `N = 2^{bits} = {colors}`.\n"
                f"Ответ: **{ans}**."
            )
        return _task("inf-4", "inf", "ege", "7, 11", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        mode = rng.choice(["password", "audio"])
        if mode == "password":
            alpha = rng.choice([10, 12, 16, 20, 26, 30, 52, 60])
            i = math.ceil(math.log2(alpha))
            length = rng.randint(7, 18)
            bytes_per_user = math.ceil(length * i / 8)
            users = rng.choice([10, 15, 20, 25, 30, 40, 50])
            total_bytes = bytes_per_user * users
            statement = (
                f"Каждый пароль состоит из `{length}` символов, каждый из которых выбирается из `{alpha}`-символьного алфавита. "
                "Для хранения каждого пароля отводится минимально возможное **целое число байт** (побитовое кодирование). "
                f"Сколько **байт** потребуется для хранения `{users}` паролей?"
            )
            ans = total_bytes
            hints = [
                f"Найди минимальную степень двойки `2^i ≥ {alpha}` — столько бит нужно на один символ.",
                f"Умножь `{length}` на `i` и округли **вверх** до целого числа байт (дели на `8`).",
                f"Умножь объём одного пароля в байтах на количество паролей `{users}`.",
            ]
            solution = (
                f"Так как `2^{i-1} = {2**(i-1)} < {alpha} ≤ {2**i} = 2^{i}`, на символ нужно `i = {i}` бит.\n"
                f"Один пароль: `{length} · {i} = {length*i}` бит → округляем вверх до `{bytes_per_user}` байт.\n"
                f"Для `{users}` паролей: `{bytes_per_user} · {users} = {total_bytes}` байт.\n"
                f"Ответ: **{ans}**."
            )
        else:
            ch = rng.choice([1, 2])
            ch_word = "моно" if ch == 1 else "стерео"
            freq = rng.choice([8, 16, 32, 64])  # kHz -> * 1000
            depth = rng.choice([8, 16, 24])
            # Pick seconds divisible nicely by 1024? Easier: express in bits -> bytes -> KB with exact division
            # freq * 1000 * ch * depth * sec / 8192 = integer -> choose freq in {16, 32, 64} and sec multiple of 8
            sec = rng.choice([16, 32, 48, 64])
            # Ensure exact KB:
            while (ch * freq * 1000 * depth * sec) % (8 * 1024) != 0:
                sec += 16
            kb = (ch * freq * 1000 * depth * sec) // (8 * 1024)
            statement = (
                f"Выполняется {ch_word}-запись звука с частотой дискретизации `{freq}` кГц и разрешением `{depth}` бит "
                f"в течение `{sec}` секунд. Определите объём файла в **килобайтах** (без сжатия)."
            )
            ans = kb
            hints = [
                "Формула объёма аудио: `V = каналы · частота(Гц) · глубина(бит) · время(с)`.",
                f"Не забудь перевести `{freq}` кГц в Гц (умножить на `1000`), а для {ch_word} взять `{ch}` канал(а).",
                "Переведи биты в килобайты делением на `8 · 1024 = 8192`.",
            ]
            solution = (
                f"`V = {ch} · {freq*1000} · {depth} · {sec} / (8 · 1024) = {kb}` Кбайт.\n"
                f"Ответ: **{ans}**."
            )
        return _task("inf-4", "inf", "ege", "7, 11", 2, statement, str(ans), solution, hints)

    # difficulty 3: №11 user record (password + extra data) or №7 transmission time
    mode = rng.choice(["user_record", "transmit"])
    if mode == "user_record":
        alpha = rng.choice([14, 22, 26, 35, 50, 62])
        i = math.ceil(math.log2(alpha))
        length = rng.randint(10, 22)
        pw_bytes = math.ceil(length * i / 8)
        extra = rng.choice([8, 12, 16, 20, 24, 30])
        users = rng.choice([20, 25, 32, 40, 50, 64])
        total_bytes = (pw_bytes + extra) * users
        statement = (
            f"При регистрации каждому пользователю выдаётся идентификатор из `{length}` символов "
            f"из алфавита мощностью `{alpha}` (хранится посимвольно в минимально возможном целом числе байт) "
            f"и дополнительные сведения объёмом `{extra}` байт. "
            f"Сколько **байт** нужно для хранения данных `{users}` пользователей?"
        )
        ans = total_bytes
        hints = [
            f"Вычисли разрядность символа `i`: минимальное целое, при котором `2^i ≥ {alpha}`.",
            "Переведи длину идентификатора в биты (`L · i`), а затем округли **вверх** до целого числа байт.",
            f"Сложи байты идентификатора и `{extra}` байт доп. сведений, затем умножь на `{users}`.",
        ]
        solution = (
            f"На символ нужно `i = {i}` бит (`2^{i} = {2**i} ≥ {alpha}`).\n"
            f"Идентификатор: `⌈{length}·{i} / 8⌉ = {pw_bytes}` байт.\n"
            f"На пользователя: `{pw_bytes} + {extra} = {pw_bytes + extra}` байт.\n"
            f"На `{users}` пользователей: `{(pw_bytes + extra)} · {users} = {total_bytes}` байт.\n"
            f"Ответ: **{ans}**."
        )
    else:
        w = rng.choice([512, 1024])
        h = rng.choice([256, 512, 768])
        bits = rng.choice([8, 16, 24])
        speed_kbps = rng.choice([64, 128, 256, 512])  # Kbit/s = speed * 1024 bit/s
        total_bits = w * h * bits
        if total_bits % (speed_kbps * 1024) != 0:
            h = 512
            total_bits = w * h * bits
        sec = total_bits // (speed_kbps * 1024)
        statement = (
            f"Изображение размером `{w} × {h}` пикселей с глубиной цвета `{bits}` бит передаётся по каналу со скоростью "
            f"`{speed_kbps}` Кбит/с (`1 Кбит = 1024 бит`). За сколько **секунд** оно передастся полностью?"
        )
        ans = sec
        hints = [
            "Пересчитай объём изображения именно в **битах** (`ширина · высота · глубина_цвета`).",
            f"Скорость канала в битах в секунду: `{speed_kbps} · 1024`.",
            "Раздели объём в битах на скорость в бит/с.",
        ]
        solution = (
            f"Объём: `{w} · {h} · {bits} = {total_bits}` бит.\n"
            f"Скорость: `{speed_kbps} · 1024 = {speed_kbps * 1024}` бит/с.\n"
            f"Время: `{total_bits} / {speed_kbps * 1024} = {sec}` с.\n"
            f"Ответ: **{ans}**."
        )
    return _task("inf-4", "inf", "ege", "7, 11", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-5 (Рекурсия и динамика в алгоритмах)
# ---------------------------------------------------------------------------

def _gen_inf5(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        base_val = rng.randint(1, 5)
        k = rng.randint(2, 4)
        c = rng.randint(1, 6)
        n = rng.randint(4, 6)
        def F(x: int) -> int:
            return base_val if x == 1 else k * F(x - 1) + c
        ans = F(n)
        code = (
            f"def F(n):\n"
            f"    if n == 1:\n"
            f"        return {base_val}\n"
            f"    return {k} * F(n - 1) + {c}\n\n"
            f"print(F({n}))"
        )
        statement = f"Чему равно значение функции `F({n})`?\n\n```python\n{code}\n```"
        hints = [
            "Начни вычисления снизу вверх — от базового случая `F(1)`.",
            f"Выпиши таблицу: `F(1) = {base_val}`, затем `F(2) = {k}·F(1) + {c}` и так далее.",
            f"Аккуратно дойди до `F({n})`, не пропустив ни одного шага.",
        ]
        trace = [f"`F(1) = {base_val}`"]
        for i in range(2, n + 1):
            trace.append(f"`F({i}) = {k}·{F(i-1)} + {c} = {F(i)}`")
        solution = "Вычисляем снизу вверх:\n" + "\n".join(f"- {t}" for t in trace) + f"\nОтвет: **{ans}**."
        return _task("inf-5", "inf", "ege", "16, 23", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        a = rng.randint(1, 3)
        b = rng.randint(1, 4)
        step2 = rng.choice([2, 3])
        n = rng.randint(6, 9)
        cache: dict[int, int] = {}
        def F(x: int) -> int:
            if x <= 1:
                return a
            if x == 2:
                return b
            if x not in cache:
                cache[x] = F(x - 1) + F(x - step2)
            return cache[x]
        ans = F(n)
        code = (
            f"def F(n):\n"
            f"    if n <= 1:\n"
            f"        return {a}\n"
            f"    if n == 2:\n"
            f"        return {b}\n"
            f"    return F(n - 1) + F(n - {step2})\n\n"
            f"print(F({n}))"
        )
        statement = f"Что выведет программа на Python?\n\n```python\n{code}\n```"
        hints = [
            "Чтобы не запутаться в дереве рекурсии, строй таблицу значений от `F(0)`/`F(1)` вверх!",
            f"Внимательно проверь оба базовых случая: `F(n) = {a}` при `n ≤ 1` и `F(2) = {b}`.",
            f"На каждом шаге складывай `F(i − 1)` и `F(i − {step2})` до `i = {n}`.",
        ]
        rows = ", ".join(f"F({i})={F(i)}" for i in range(1, n + 1))
        solution = f"Таблица значений (динамика снизу вверх):\n`{rows}`.\nОтвет: **{ans}**."
        return _task("inf-5", "inf", "ege", "16, 23", 2, statement, str(ans), solution, hints)

    # difficulty 3: ЕГЭ №23 executor DP
    start = rng.randint(1, 4)
    add_step = rng.choice([1, 2])
    mult_step = rng.choice([2, 3])
    mid = start + rng.randint(2, 4)
    end = mid * mult_step + rng.randint(1, 3)
    if end > 28:
        end = mid * 2 + 1
        mult_step = 2

    def count_ways(s: int, e: int) -> int:
        if s > e:
            return 0
        dp = [0] * (e + 1)
        dp[s] = 1
        for x in range(s, e + 1):
            if x + add_step <= e:
                dp[x + add_step] += dp[x]
            if x * mult_step <= e:
                dp[x * mult_step] += dp[x]
        return dp[e]

    w1 = count_ways(start, mid)
    w2 = count_ways(mid, end)
    if w1 == 0 or w2 == 0:
        add_step = 1
        w1 = count_ways(start, mid)
        w2 = count_ways(mid, end)
    ans = w1 * w2
    statement = (
        f"У исполнителя две команды:\n"
        f"1. Прибавь `{add_step}`\n"
        f"2. Умножь на `{mult_step}`\n\n"
        f"Сколько существует программ, которые преобразуют число `{start}` в `{end}`, "
        f"и при этом траектория вычислений **содержит** число `{mid}`?"
    )
    hints = [
        f"Разбей задачу на две независимые части: сначала из `{start}` в `{mid}`, потом из `{mid}` в `{end}`.",
        "Для каждой части заполни массив `dp[x]` (количество способов получить число `x`).",
        f"Итоговое количество программ равно **произведению** `ways({start} → {mid}) · ways({mid} → {end})`!",
    ]
    solution = (
        f"Решаем динамическим программированием:\n"
        f"- Из `{start}` в `{mid}`: `{w1}` способ(а/ов).\n"
        f"- Из `{mid}` в `{end}`: `{w2}` способ(а/ов).\n"
        f"По правилу умножения: `{w1} · {w2} = {ans}`.\n"
        f"Ответ: **{ans}**."
    )
    return _task("inf-5", "inf", "ege", "16, 23", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-1 (Дроби, степени и проценты)
# ---------------------------------------------------------------------------

def _gen_oge_math1(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        den1 = rng.choice([2, 4, 5, 8, 10, 20])
        den2 = rng.choice([4, 5, 8, 10, 20, 25])
        n1 = rng.randint(1, den1 * 2 - 1)
        n2 = rng.randint(1, den2 - 1)
        if n1 % den1 == 0:
            n1 += 1
        op = rng.choice(["+", "−"])
        f1 = Fraction(n1, den1)
        f2 = Fraction(n2, den2)
        res = f1 + f2 if op == "+" else f1 - f2
        ans_str = _fmt_decimal(res)
        statement = f"Найдите значение выражения `{n1}/{den1} {op} {n2}/{den2}`. Ответ запишите в виде десятичной дроби."
        hints = [
            "Можно либо привести обе дроби к общему знаменателю, либо сразу перевести каждую в десятичную дробь.",
            f"Проверь: `{n1}/{den1} = {_fmt_decimal(f1)}` и `{n2}/{den2} = {_fmt_decimal(f2)}`.",
            f"Выполни действие `{op}` аккуратно по разрядам после запятой и проверь знак результата.",
        ]
        solution = (
            f"Переведём дроби в десятичные: `{n1}/{den1} = {_fmt_decimal(f1)}`, `{n2}/{den2} = {_fmt_decimal(f2)}`.\n"
            f"Считаем: `{_fmt_decimal(f1)} {op} {_fmt_decimal(f2)} = {ans_str}`.\n"
            f"Ответ: **{ans_str}**."
        )
        return _task("oge-math-1", "math", "oge", "6–8", 1, statement, ans_str, solution, hints)

    if difficulty == 2:
        base = rng.choice([2, 3, 5])
        m = rng.randint(4, 8)
        n = rng.randint(2, 6)
        total_top = m + n
        k = total_top - rng.randint(1, 4 if base == 2 else 3)
        diff = total_top - k
        ans = base ** diff
        statement = f"Найдите значение выражения `({base}^{m} · {base}^{n}) / {base}^{k}`."
        hints = [
            "Вспомни свойства степеней: при умножении одинаковых оснований показатели складываются.",
            "При делении одинаковых оснований показатели вычитаются: `a^p / a^q = a^(p−q)`.",
            f"Сначала посчитай итоговый показатель `({m} + {n}) − {k}`, а затем возведи `{base}` в эту степень.",
        ]
        solution = (
            f"Упрощаем по свойствам степеней: `{base}^({m} + {n} − {k}) = {base}^{diff} = {ans}`.\n"
            f"Ответ: **{ans}**."
        )
        return _task("oge-math-1", "math", "oge", "6–8", 2, statement, str(ans), solution, hints)

    # difficulty 3: percentage discount / markup
    base_price = rng.choice([400, 500, 600, 800, 1000, 1200, 1500, 2000, 2500])
    pct1 = rng.choice([10, 15, 20, 25, 30])
    mode = rng.choice(["discount", "two_step"])
    if mode == "discount":
        final_price = base_price * (100 - pct1) // 100
        statement = f"Футболка стоила `{base_price}` рублей. Во время акции цену снизили на `{pct1}%`. Сколько рублей стала стоить футболка?"
        hints = [
            f"`1%` от числа — это сотая часть (`{base_price} / 100 = {base_price // 100}`).",
            f"Скидка `{pct1}%` составляет `{base_price * pct1 // 100}` рублей — либо сразу умножай на `{(100 - pct1)/100}`.",
            "Вычти размер скидки из исходной цены.",
        ]
        solution = (
            f"Новая цена составляет `{100 - pct1}%` от исходной:\n"
            f"`{base_price} · {(100 - pct1)} / 100 = {final_price}` рублей.\n"
            f"Ответ: **{final_price}**."
        )
    else:
        pct2 = rng.choice([10, 20])
        after1 = Fraction(base_price * (100 + pct1), 100)
        after2 = after1 * Fraction(100 - pct2, 100)
        final_price = _fmt_decimal(after2)
        statement = (
            f"Цена товара была `{base_price}` рублей. Сначала её повысили на `{pct1}%`, "
            f"а затем новую цену снизили на `{pct2}%`. Какой стала итоговая цена (в рублях)?"
        )
        hints = [
            "Второй процент считается НЕ от исходной цены, а от уже **новой** цены!",
            f"После повышения на `{pct1}%` цена равна `{base_price} · {_fmt_decimal(Fraction(100+pct1,100))} = {_fmt_decimal(after1)}`.",
            f"Теперь умножь новую цену на `{_fmt_decimal(Fraction(100-pct2,100))}`.",
        ]
        solution = (
            f"1) После повышения на `{pct1}%`: `{_fmt_decimal(after1)}` руб.\n"
            f"2) После снижения на `{pct2}%`: `{_fmt_decimal(after1)} · {_fmt_decimal(Fraction(100-pct2,100))} = {final_price}` руб.\n"
            f"Ответ: **{final_price}**."
        )
    return _task("oge-math-1", "math", "oge", "6–8", 3, statement, str(final_price), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-2 (Линейные и квадратные уравнения, системы)
# ---------------------------------------------------------------------------

def _gen_oge_math2(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        x0 = rng.randint(-9, 12)
        while x0 == 0:
            x0 = rng.randint(-9, 12)
        a = rng.randint(2, 6)
        c = rng.randint(-4, 5)
        while c == a:
            c = rng.randint(-4, 5)
        b = rng.randint(-12, 12)
        d = (a - c) * x0 + b
        lhs = _fmt_linear(a, b)
        rhs = _fmt_linear(c, d) if c != 0 else str(d)
        statement = f"Решите линейное уравнение `{lhs} = {rhs}`."
        hints = [
            "Перенеси все слагаемые с `x` в левую часть, а числа — в правую.",
            "При переносе через знак `=` обязательно меняй знак слагаемого на противоположный!",
            f"Приведи подобные слагаемые: получится `({a} − ({c}))x = {d} − ({b})`.",
        ]
        solution = (
            f"Переносим слагаемые: `{a - c}x = {d - b}`.\n"
            f"Делим на `{a - c}`: `x = {x0}`.\n"
            f"Ответ: **{x0}**."
        )
        return _task("oge-math-2", "math", "oge", "9", 1, statement, str(x0), solution, hints)

    if difficulty == 2:
        r1 = rng.randint(-8, 8)
        r2 = rng.randint(-8, 8)
        while r1 == r2:
            r2 = rng.randint(-8, 8)
        b = -(r1 + r2)
        c = r1 * r2
        lo, hi = sorted((r1, r2))
        q_parts = ["x²"]
        if b > 0:
            q_parts.append(f"+ {b}x")
        elif b < 0:
            q_parts.append(f"− {abs(b)}x")
        if c > 0:
            q_parts.append(f"+ {c}")
        elif c < 0:
            q_parts.append(f"− {abs(c)}")
        q_expr = " ".join(q_parts)
        ask = rng.choice(["smaller", "larger", "both"])
        if ask == "smaller":
            statement = f"Решите уравнение `{q_expr} = 0`. В ответе запишите **меньший** корень."
            ans_str = str(lo)
            atype = "integer"
        elif ask == "larger":
            statement = f"Решите уравнение `{q_expr} = 0`. В ответе запишите **больший** корень."
            ans_str = str(hi)
            atype = "integer"
        else:
            statement = f"Решите уравнение `{q_expr} = 0`. Запишите корни через точку с запятой."
            ans_str = f"{lo}; {hi}"
            atype = "set"
        hints = [
            "Уравнение приведённое — можно использовать теорему Виета или дискриминант `D = b² − 4ac`.",
            f"По теореме Виета: сумма корней `{-b}`, произведение `{c}`.",
            "Перечитай вопрос: нужно записать меньший корень, больший корень или оба через `;`.",
        ]
        solution = (
            f"Корни уравнения `{q_expr} = 0`: `{lo}` и `{hi}`.\n"
            f"Ответ: **{ans_str}**."
        )
        t_obj = _task("oge-math-2", "math", "oge", "9", 2, statement, ans_str, solution, hints)
        t_obj["answer_type"] = atype
        return t_obj

    # difficulty 3: 2x2 linear system
    x0 = rng.randint(-5, 7)
    y0 = rng.randint(-5, 7)
    while x0 == 0 and y0 == 0:
        x0 = rng.randint(1, 5)
    s = x0 + y0
    a = rng.choice([2, 3, 4])
    b = rng.choice([-2, -1, 1, 2, 3])
    while b == a:
        b = rng.choice([-2, -1, 1, 2])
    t = a * x0 + b * y0
    eq2 = f"{a}x + {b}y = {t}" if b > 0 else f"{a}x − {abs(b)}y = {t}"
    ask = rng.choice(["both", "x", "y"])
    if ask == "both":
        statement = f"Решите систему уравнений: `x + y = {s}` и `{eq2}`. Запишите ответ в виде `x; y`."
        ans_str = f"{x0}; {y0}"
        atype = "ordered_tuple"
    elif ask == "x":
        statement = f"Решите систему уравнений: `x + y = {s}` и `{eq2}`. В ответе запишите значение **`x`**."
        ans_str = str(x0)
        atype = "integer"
    else:
        statement = f"Решите систему уравнений: `x + y = {s}` и `{eq2}`. В ответе запишите значение **`y`**."
        ans_str = str(y0)
        atype = "integer"
    hints = [
        f"Из первого уравнения удобно выразить `y = {s} − x`.",
        f"Подставь выражение для `y` во второе уравнение `{eq2}` и раскрой скобки, следя за знаками!",
        "После нахождения первой переменной не забудь вычислить вторую и сверить оба уравнения.",
    ]
    solution = (
        f"Выражаем `y = {s} − x` и подставляем во второе уравнение:\n"
        f"`{a}x + ({b})({s} − x) = {t}` ⇒ `{a - b}x = {t - b * s}` ⇒ `x = {x0}`.\n"
        f"Тогда `y = {s} − ({x0}) = {y0}`.\n"
        f"Ответ: **{ans_str}**."
    )
    t_obj = _task("oge-math-2", "math", "oge", "9", 3, statement, ans_str, solution, hints)
    t_obj["answer_type"] = atype
    return t_obj


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-3 (Треугольники, углы и теорема Пифагора)
# ---------------------------------------------------------------------------

def _gen_oge_math3(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        mode = rng.choice(["sum", "isosceles_base", "exterior"])
        if mode == "sum":
            a = rng.randint(25, 85)
            b = rng.randint(25, 130 - a)
            c = 180 - a - b
            statement = f"Два угла треугольника равны `{a}°` и `{b}°`. Найдите третий угол (в градусах)."
            ans = c
            hints = [
                "Вспомни главную теорему об углах треугольника.",
                "Сумма углов любого треугольника равна `180°`.",
                f"Вычти `{a} + {b}` из `180`.",
            ]
            solution = f"Третий угол равен `180° − ({a}° + {b}°) = {c}°`.\nОтвет: **{ans}**."
        elif mode == "isosceles_base":
            vertex = rng.randrange(24, 130, 2)
            base_ang = (180 - vertex) // 2
            statement = f"В равнобедренном треугольнике угол при вершине равен `{vertex}°`. Найдите угол при основании (в градусах)."
            ans = base_ang
            hints = [
                "В равнобедренном треугольнике углы при основании **равны**.",
                f"Сумма двух углов при основании равна `180° − {vertex}°`.",
                "Раздели полученную разность пополам!",
            ]
            solution = f"Угол при основании: `(180° − {vertex}°) / 2 = {base_ang}°`.\nОтвет: **{ans}**."
        else:
            a = rng.randint(30, 80)
            b = rng.randint(30, 90)
            ext = a + b
            statement = f"Два угла треугольника, не смежных с внешним углом, равны `{a}°` и `{b}°`. Найдите этот внешний угол (в градусах)."
            ans = ext
            hints = [
                "Внешний угол треугольника равен сумме двух внутренних углов, не смежных с ним.",
                "Или найди третий внутренний угол `180° − (a + b)`, а затем смежный с ним.",
                f"Сложи `{a}°` и `{b}°`.",
            ]
            solution = f"Внешний угол равен `{a}° + {b}° = {ext}°`.\nОтвет: **{ans}**."
        return _task("oge-math-3", "math", "oge", "15–17", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        mode = rng.choice(["pythag", "area"])
        if mode == "pythag":
            a0, b0, c0 = rng.choice(_PYTHAG_TRIPLES[:4])
            k = rng.randint(1, 5)
            a, b, c = a0 * k, b0 * k, c0 * k
            statement = f"Катеты прямоугольного треугольника равны `{a}` и `{b}`. Найдите его гипотенузу."
            ans = c
            hints = [
                "Примени теорему Пифагора: `c² = a² + b²`.",
                f"Сложи `{a}²` и `{b}²`.",
                "Извлеки квадратный корень из полученного числа.",
            ]
            solution = f"`c = √({a}² + {b}²) = √{c*c} = {c}`.\nОтвет: **{ans}**."
        else:
            base = rng.randrange(6, 26, 2)
            height = rng.randint(4, 15)
            area = base * height // 2
            statement = f"Сторона треугольника равна `{base}`, а высота, проведённая к этой стороне, равна `{height}`. Найдите площадь треугольника."
            ans = area
            hints = [
                "Вспомни формулу площади треугольника через сторону и высоту к ней.",
                "Не забудь коэффициент `1/2`: `S = (a · h) / 2`!",
                f"Вычисли `({base} · {height}) / 2`.",
            ]
            solution = f"`S = ({base} · {height}) / 2 = {area}`.\nОтвет: **{ans}**."
        return _task("oge-math-3", "math", "oge", "15–17", 2, statement, str(ans), solution, hints)

    # difficulty 3: inscribed/central angle or trapezoid midline/area
    mode = rng.choice(["circle_angle", "trap_area"])
    if mode == "circle_angle":
        inscribed = rng.randint(18, 78)
        central = 2 * inscribed
        if rng.random() < 0.5:
            statement = f"Вписанный угол окружности опирается на дугу, на которую опирается центральный угол `{central}°`. Найдите величину вписанного угла (в градусах)."
            ans = inscribed
            hints = [
                "Сравни вписанный и центральный углы, опирающиеся на одну и ту же дугу.",
                "Вписанный угол в **два раза меньше** соответствующего центрального угла!",
                f"Раздели `{central}°` на `2`.",
            ]
            solution = f"Вписанный угол равен половине центрального: `{central}° / 2 = {inscribed}°`.\nОтвет: **{ans}**."
        else:
            statement = f"Вписанный угол окружности равен `{inscribed}°`. Найдите величину центрального угла, опирающегося на ту же дугу (в градусах)."
            ans = central
            hints = [
                "Центральный угол и вписанный угол опираются на одну и ту же дугу.",
                "Центральный угол в **два раза больше** вписанного угла!",
                f"Умножь `{inscribed}°` на `2`.",
            ]
            solution = f"Центральный угол вдвое больше вписанного: `2 · {inscribed}° = {central}°`.\nОтвет: **{ans}**."
    else:
        a = rng.randint(4, 14)
        b = a + rng.randrange(2, 14, 2)
        h = rng.randint(3, 12)
        area = (a + b) * h // 2
        statement = f"Основания трапеции равны `{a}` и `{b}`, а высота равна `{h}`. Найдите площадь трапеции."
        ans = area
        hints = [
            "Площадь трапеции равна произведению полусуммы оснований на высоту.",
            f"Сначала найди среднюю линию: `({a} + {b}) / 2`.",
            f"Умножь полученную среднюю линию на высоту `{h}`.",
        ]
        solution = f"`S = ({a} + {b}) / 2 · {h} = {(a+b)//2} · {h} = {area}`.\nОтвет: **{ans}**."
    return _task("oge-math-3", "math", "oge", "15–17", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-1 (Объём текста и кодировки)
# ---------------------------------------------------------------------------

def _gen_oge_inf1(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        bpc = rng.choice([8, 16, 32])
        byte_pc = bpc // 8
        words = [
            "«Москва, Казань, Омск, Тула — города России.»",
            "«Пифагор и Байт любят честный ЕГЭ без шпор!»",
            "«Учиться легко, когда шаг за шагом идёшь к цели.»",
            "«Клен, береза, дуб, осина, ясень — деревья леса.»",
            "«Кот рисует треугольник, а бобер пишет алгоритм.»",
            "«Математика — царица наук, информатика — ее ключ.»",
            "«Семь раз отмерь, один раз отрежь — правило кода.»",
        ]
        text = rng.choice(words)
        # Strip outer guillemets for character count clarity
        inner = text.strip("«»")
        length = len(inner)
        ans_bytes = length * byte_pc
        statement = (
            f"В кодировке, где каждый символ кодируется `{bpc}` битами, записана строка (без учёта кавычек):\n"
            f"`{text}`\n"
            "Определите информационный объём этого сообщения в **байтах**."
        )
        hints = [
            f"Переведи размер одного символа в байты: `{bpc} / 8 = {byte_pc}` байт.",
            "Не забудь посчитать **все** символы внутри кавычек: пробелы, запятые, тире и точку!",
            f"Умножь общее количество символов (`{length}`) на `{byte_pc}`.",
        ]
        solution = (
            f"В строке ровно `{length}` символов (включая пробелы и знаки препинания).\n"
            f"Один символ занимает `{bpc} / 8 = {byte_pc}` байт.\n"
            f"Итог: `{length} · {byte_pc} = {ans_bytes}` байт.\n"
            f"Ответ: **{ans_bytes}**."
        )
        return _task("oge-inf-1", "inf", "oge", "1", 1, statement, str(ans_bytes), solution, hints)

    if difficulty == 2:
        bpc = rng.choice([8, 16, 32])
        byte_pc = bpc // 8
        word_len = rng.randint(4, 10)
        removed_chars = word_len + 2  # word + comma + space
        delta_bytes = removed_chars * byte_pc
        statement = (
            f"В кодировке, где каждый символ занимает `{bpc}` бит, записан список слов через запятую и пробел. "
            f"Ученик вычеркнул одно слово, а также ставшие лишними запятую и пробел. "
            f"Размер предложения уменьшился на `{delta_bytes}` байт. Сколько **букв** было в вычеркнутом слове?"
        )
        ans = word_len
        hints = [
            f"Сначала узнай, сколько всего символов удалили: раздели `{delta_bytes}` байт на `{byte_pc}` байт/символ.",
            "Вместе со словом удалили ещё **2 лишних символа** — запятую и пробел!",
            "Вычти `2` из общего числа удалённых символов.",
        ]
        solution = (
            f"Один символ = `{bpc} / 8 = {byte_pc}` байт.\n"
            f"Всего удалено символов: `{delta_bytes} / {byte_pc} = {removed_chars}`.\n"
            f"Убираем запятую и пробел (`2` символа): `{removed_chars} − 2 = {word_len}` букв.\n"
            f"Ответ: **{ans}**."
        )
        return _task("oge-inf-1", "inf", "oge", "1", 2, statement, str(ans), solution, hints)

    # difficulty 3: pages * lines * chars in KB
    bpc = rng.choice([8, 16])
    byte_pc = bpc // 8
    pages = rng.choice([4, 8, 16, 32])
    lines = rng.choice([32, 64])
    chars = rng.choice([32, 48, 64])
    total_bytes = pages * lines * chars * byte_pc
    kb = total_bytes // 1024
    statement = (
        f"Документ содержит `{pages}` страниц, на каждой странице `{lines}` строк по `{chars}` символов. "
        f"Каждый символ кодируется `{bpc}` битами. Определите объём документа в **килобайтах**."
    )
    hints = [
        f"Один символ занимает `{bpc} / 8 = {byte_pc}` байт.",
        "Найди общее число символов: `страницы · строки · символы`.",
        "Переведи байты в килобайты делением на `1024` (удобно сокращать степени двойки!).",
    ]
    solution = (
        f"`V = ({pages} · {lines} · {chars} · {byte_pc}) / 1024 = {kb}` Кбайт.\n"
        f"Ответ: **{kb}**."
    )
    return _task("oge-inf-1", "inf", "oge", "1", 3, statement, str(kb), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-2 (Логические высказывания)
# ---------------------------------------------------------------------------

def _gen_oge_inf2(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        a = rng.randint(5, 30)
        b = a + rng.randint(6, 20)
        ask = rng.choice(["min", "max"])
        if ask == "min":
            # NOT(x <= a) AND (x < b) => x >= a + 1
            ans = a + 1
            statement = f"Напишите **наименьшее** целое число `x`, для которого истинно высказывание: `НЕ (x ≤ {a}) И (x < {b})`."
            hints = [
                f"Сними отрицание `НЕ (x ≤ {a})`: оно превращается в строгое неравенство `x > {a}`.",
                f"Ищем целые числа, удовлетворяющие `x > {a}` и `x < {b}`.",
                f"Какое самое маленькое **целое** число строго больше `{a}`?",
            ]
            solution = f"`НЕ (x ≤ {a})` ⇔ `x > {a}`. Наименьшее целое решение: `{ans}`.\nОтвет: **{ans}**."
        else:
            ans = b - 1
            statement = f"Напишите **наибольшее** целое число `x`, для которого истинно высказывание: `(x > {a}) И НЕ (x ≥ {b})`."
            hints = [
                f"Сними отрицание `НЕ (x ≥ {b})`: оно превращается в `x < {b}`.",
                f"Нужны целые числа, которые одновременно больше `{a}` и строго меньше `{b}`.",
                f"Какое самое большое целое число строго меньше `{b}`?",
            ]
            solution = f"`НЕ (x ≥ {b})` ⇔ `x < {b}`. Наибольшее целое решение: `{ans}`.\nОтвет: **{ans}**."
        return _task("oge-inf-2", "inf", "oge", "3", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        a = rng.randint(10, 40)
        b = a + rng.randint(12, 30)
        parity = rng.choice(["even", "odd"])
        word = "чётное" if parity == "even" else "нечётное"
        neg_word = "нечётное" if parity == "even" else "чётное"
        ask = rng.choice(["min", "max"])
        matches = [
            x for x in range(a + 1, b)
            if (x % 2 == 0 if parity == "even" else x % 2 == 1)
        ]
        ans = matches[0] if ask == "min" else matches[-1]
        ask_word = "наименьшее" if ask == "min" else "наибольшее"
        statement = (
            f"Напишите **{ask_word}** целое число `x`, для которого истинно высказывание: "
            f"`(x > {a}) И НЕ (x ≥ {b}) И НЕ (x {neg_word})`."
        )
        hints = [
            "Раскрой все `НЕ` в начале: `НЕ (x ≥ B)` ⇒ `x < B`, а `НЕ (x " + neg_word + ")` ⇒ `x " + word + "`.",
            f"Диапазон целых чисел: от `{a + 1}` до `{b - 1}` включительно.",
            f"Выбери {ask_word} **{word}** число в этом диапазоне!",
        ]
        solution = (
            f"Условие равносильно: `{a} < x < {b}` и `x` — {word}.\n"
            f"Подходят числа от `{matches[0]}` до `{matches[-1]}`.\n"
            f"Выбираем {ask_word}: **{ans}**."
        )
        return _task("oge-inf-2", "inf", "oge", "3", 2, statement, str(ans), solution, hints)

    # difficulty 3: count integers satisfying condition with divisibility
    a = rng.randint(10, 35)
    b = a + rng.randint(15, 35)
    k = rng.choice([3, 4, 5])
    matches = [x for x in range(a, b + 1) if x % k == 0]
    ans = len(matches)
    statement = (
        f"Сколько целых чисел `x` удовлетворяют высказыванию: "
        f"`НЕ (x < {a}) И НЕ (x > {b}) И (x кратно {k})`?"
    )
    hints = [
        f"`НЕ (x < {a})` означает `x ≥ {a}` (граница **включается**!), а `НЕ (x > {b})` означает `x ≤ {b}`.",
        f"Выпиши первое и последнее число из отрезка `[{a}; {b}]`, которые делятся на `{k}` без остатка.",
        f"Не ошибись на `±1` при подсчёте количества: `(последнее − первое) / {k} + 1`!",
    ]
    solution = (
        f"Нужны числа из отрезка `[{a}; {b}]`, кратные `{k}`: `{matches}`.\n"
        f"Их ровно **{ans}**.\n"
        f"Ответ: **{ans}**."
    )
    return _task("oge-inf-2", "inf", "oge", "3", 3, statement, str(ans), solution, hints)


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-3 (Алгоритмы, циклы и двоичная запись)
# ---------------------------------------------------------------------------

def _gen_oge_inf3(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        nums = rng.sample(range(25, 140), 3)
        bases = [16, 8, 2]
        rng.shuffle(bases)
        reps = [f"{_to_base(n, b)} ({b})" for n, b in zip(nums, bases)]
        ask = rng.choice(["max", "min"])
        ans = max(nums) if ask == "max" else min(nums)
        ask_word = "максимальное" if ask == "max" else "минимальное"
        statement = (
            f"Среди приведённых трёх чисел, записанных в различных системах счисления, найдите **{ask_word}** "
            "и запишите его в ответе в **десятичной** системе счисления:\n"
            f"`{reps[0]}`, `{reps[1]}`, `{reps[2]}`."
        )
        hints = [
            "Переведи все три числа в привычную десятичную систему счисления.",
            "В 16-ричной системе не забудь: `A=10, B=11, C=12, D=13, E=14, F=15`.",
            f"Сравни три полученных десятичных числа и выпиши именно **{ask_word}**!",
        ]
        detail = ", ".join(f"`{r} = {n}`" for r, n in zip(reps, nums))
        solution = f"Переводим в десятичную систему: {detail}.\n{ask_word.capitalize()} число: **{ans}**."
        return _task("oge-inf-3", "inf", "oge", "6, 10", 1, statement, str(ans), solution, hints)

    if difficulty == 2:
        start = rng.randint(1, 5)
        stop = start + rng.randint(4, 8)
        mult = rng.choice([2, 3])
        s = sum(i * mult for i in range(start, stop))
        code = f"s = 0\nfor i in range({start}, {stop}):\n    s += i * {mult}\nprint(s)"
        statement = f"Что выведет следующая программа на Python?\n\n```python\n{code}\n```"
        hints = [
            f"В Python `range({start}, {stop})` останавливается **строго перед** `{stop}`!",
            f"Выпиши значения `i` от `{start}` до `{stop - 1}` и умножай каждое на `{mult}` (или сложи `i`, а потом умножь сумму на `{mult}`).",
            "Проверь арифметику ещё раз — особенно число слагаемых.",
        ]
        vals = list(range(start, stop))
        solution = (
            f"`range({start}, {stop})` даёт `{vals}`.\n"
            f"Сумма `i`: `{sum(vals)}`, умножаем на `{mult}` → `s = {s}`.\n"
            f"Ответ: **{s}**."
        )
        return _task("oge-inf-3", "inf", "oge", "6, 10", 2, statement, str(s), solution, hints)

    # difficulty 3: classic ОГЭ №6 count YES pairs
    op = rng.choice(["or", "and"])
    a = rng.randint(4, 8)
    b = rng.randint(4, 8)
    pairs = [(rng.randint(-3, 12), rng.randint(-3, 12)) for _ in range(9)]
    if op == "or":
        cond_code = f"s > {a} or t > {b}"
        yes_count = sum(1 for s, t in pairs if s > a or t > b)
    else:
        cond_code = f"s > {a} and t > {b}"
        yes_count = sum(1 for s, t in pairs if s > a and t > b)
    pairs_str = "; ".join(f"({s}, {t})" for s, t in pairs)
    code = f"if {cond_code}:\n    print('YES')\nelse:\n    print('NO')"
    statement = (
        f"Было проведено 9 запусков программы, в которых в качестве `(s, t)` вводились пары:\n"
        f"`{pairs_str}`.\n\n"
        f"Сколько раз программа напечатала **`YES`**?\n\n```python\n{code}\n```"
    )
    hints = [
        f"Проверь логический оператор: `{'или (or) — достаточно выполнения хотя бы одного условия' if op == 'or' else 'и (and) — должны выполниться оба условия сразу'}`.",
        f"Обрати внимание, что неравенства **строгие** (`>`), поэтому равенство `{a}` или `{b}` НЕ подходит!",
        "Отметь плюсиком каждую подходящую пару и пересчитай количество плюсов.",
    ]
    matched = [
        f"({s}, {t})"
        for s, t in pairs
        if ((s > a or t > b) if op == "or" else (s > a and t > b))
    ]
    solution = (
        f"Условию `{cond_code}` удовлетворяют пары: `{', '.join(matched) if matched else 'нет'}`.\n"
        f"Итого `YES` выведется **{yes_count}** раз(а).\n"
        f"Ответ: **{yes_count}**."
    )
    return _task("oge-inf-3", "inf", "oge", "6, 10", 3, statement, str(yes_count), solution, hints)


EXTRA_GENERATORS: dict[str, Callable[[int, random.Random], dict[str, Any]]] = {
    "math-3": _gen_math3,
    "math-4": _gen_math4,
    "math-5": _gen_math5,
    "inf-3": _gen_inf3,
    "inf-4": _gen_inf4,
    "inf-5": _gen_inf5,
    "oge-math-1": _gen_oge_math1,
    "oge-math-2": _gen_oge_math2,
    "oge-math-3": _gen_oge_math3,
    "oge-inf-1": _gen_oge_inf1,
    "oge-inf-2": _gen_oge_inf2,
    "oge-inf-3": _gen_oge_inf3,
}
