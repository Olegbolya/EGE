from __future__ import annotations

import math
import random
from typing import Any, Callable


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


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-12 (Отбор корней на отрезке, КИМ 13)
# ---------------------------------------------------------------------------

def _gen_math12(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # Count solutions of cos x = 0 or sin x = 0 in [a*pi; b*pi] (half-pi steps)
        kind = rng.choice(["sin0", "cos0"])
        a_mult = rng.randint(-2, 1)
        b_mult = a_mult + rng.randint(2, 5)
        if kind == "sin0":
            # solutions: k*pi for k in [a_mult..b_mult]
            count = b_mult - a_mult + 1
            eq_txt = "sin x = 0"
            sol_desc = f"Серия `x = πk`. На отрезке `[{a_mult}π; {b_mult}π]` подходят `k` от `{a_mult}` до `{b_mult}` — всего `{count}` корней."
        else:
            # solutions: (k + 0.5)*pi strictly inside [a_mult*pi; b_mult*pi]
            count = b_mult - a_mult
            eq_txt = "cos x = 0"
            sol_desc = f"Серия `x = π/2 + πk`. На отрезке `[{a_mult}π; {b_mult}π]` ровно `{count}` полуцелых точек."
        return _task(
            "math-12", "math", "ege", "13", 1,
            f"Сколько корней имеет уравнение `{eq_txt}` на отрезке `[{a_mult}π; {b_mult}π]`?",
            str(count),
            sol_desc,
            [
                "Запиши общую серию корней уравнения.",
                "Удобно отметить левый и правый концы отрезка на окружности.",
                "Посчитай, сколько целых `k` попадает в двойное неравенство (включая границы!).",
            ],
        )
    if difficulty == 2:
        # Count solutions of sin x = 1/2 or cos x = 1/2 on [k*pi; (k+m)*pi]
        eq = rng.choice([("sin x = 1/2", "sin"), ("cos x = 1/2", "cos")])
        eq_txt, mode = eq
        k0 = rng.randint(-2, 1)
        width = rng.randint(2, 4)  # length = width * pi
        k1 = k0 + width
        roots = []
        if mode == "sin":
            for m in range(k0 - 2, k1 + 3):
                for num in (1, 5):  # pi/6 + 2pi*m, 5pi/6 + 2pi*m
                    val = num / 6 + 2 * m
                    if k0 - 1e-9 <= val <= k1 + 1e-9:
                        roots.append(val)
        else:
            for m in range(k0 - 2, k1 + 3):
                for num in (1, -1):  # +-pi/3 + 2pi*m
                    val = num / 3 + 2 * m
                    if k0 - 1e-9 <= val <= k1 + 1e-9:
                        roots.append(val)
        ans = len(roots)
        return _task(
            "math-12", "math", "ege", "13", 2,
            f"Найдите **количество** корней уравнения `{eq_txt}` на отрезке `[{k0}π; {k1}π]`.",
            str(ans),
            f"Перебирая целые `k` в сериях `{eq_txt}`, получаем `{ans}` корней на отрезке `[{k0}π; {k1}π]`.",
            [
                "Выпиши обе серии корней с периодом `2πk`.",
                "Раздели двойное неравенство на `π`, чтобы сравнивать обычные числа.",
                "Посчитай все попавшие значения для обеих серий.",
            ],
        )
    # difficulty 3: unique root on a half-circle interval [k0*pi; (k0+1)*pi]
    eq_spec = rng.choice([
        ("cos x = 1/2", "cos", 3, (1, -1), "±π/3 + 2πk"),
        ("cos x = −1/2", "cos", 3, (2, -2), "±2π/3 + 2πk"),
        ("cos x = √2/2", "cos", 4, (1, -1), "±π/4 + 2πk"),
        ("cos x = −√2/2", "cos", 4, (3, -3), "±3π/4 + 2πk"),
        ("cos x = √3/2", "cos", 6, (1, -1), "±π/6 + 2πk"),
        ("cos x = −√3/2", "cos", 6, (5, -5), "±5π/6 + 2πk"),
    ])
    eq_txt, _mode, denom, pair_nums, series_lbl = eq_spec
    k0 = rng.randint(-5, 7)
    k1 = k0 + 1
    found = []
    for m in range(-6, 9):
        for num in pair_nums:
            n_val = num + 2 * denom * m
            if k0 * denom <= n_val <= k1 * denom:
                found.append(n_val)
    assert len(found) == 1
    n_ans = found[0]
    t_obj = _task(
        "math-12", "math", "ege", "13", 3,
        f"На отрезке `[{k0}π; {k1}π]` уравнение `{eq_txt}` имеет ровно один корень `x = m·π/{denom}`. "
        f"В ответе укажите целое число `m`.",
        str(n_ans),
        f"Из серий `x = {series_lbl}` на отрезок `[{k0}π; {k1}π]` попадает ровно один корень: `x = {n_ans}π/{denom}`, значит `m = {n_ans}`.",
        [
            f"Уравнение `{eq_txt}` имеет серии `{series_lbl}`.",
            "На каждой полуокружности `[kπ; (k+1)π]` лежит ровно одна из двух точек.",
            f"Переведи найденный корень к виду `m·π/{denom}` и запиши числитель `m`.",
        ],
    )
    t_obj["answer_type"] = "integer"
    return t_obj


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-12 (Последовательности и делители, КИМ 17, 25)
# ---------------------------------------------------------------------------

def _gen_inf12(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        n = rng.choice([24, 30, 36, 40, 42, 48, 54, 60, 72])
        # Count non-trivial divisors (excluding 1 and n)
        nontriv = [d for d in range(2, n) if n % d == 0]
        return _task(
            "inf-12", "inf", "ege", "25", 1,
            f"Сколько **нетривиальных** делителей (не считая `1` и самого числа) имеет число `{n}`?",
            str(len(nontriv)),
            f"Нетривиальные делители `{n}`: `{', '.join(map(str, nontriv))}` — всего `{len(nontriv)}`.",
            [
                "Ищи делители парами `(d, N // d)` до `√N`.",
                "Не забудь, что если `d * d == N`, делитель считается только один раз.",
                "Исключи из подсчёта `1` и само число `N`.",
            ],
        )
    if difficulty == 2:
        arr = [rng.randint(1, 20) for _ in range(rng.randint(6, 8))]
        div = rng.choice([2, 3, 4, 5])
        pairs = [(arr[i], arr[i + 1]) for i in range(len(arr) - 1) if (arr[i] + arr[i + 1]) % div == 0]
        return _task(
            "inf-12", "inf", "ege", "17", 2,
            f"Дана последовательность: `{', '.join(map(str, arr))}`. "
            f"Сколько **пар соседних** элементов имеют сумму, кратную `{div}`?",
            str(len(pairs)),
            f"Проверяем все `{len(arr) - 1}` соседних пар: подходят `{pairs if pairs else 'нет'}` — всего `{len(pairs)}`.",
            [
                f"Пар соседних элементов ровно `{len(arr) - 1}` (индексы `i` и `i + 1`).",
                f"Сложи каждую пару и проверь `(a[i] + a[i+1]) % {div} == 0`.",
                "Укажи количество подходящих пар.",
            ],
        )
    # difficulty 3: sum of two largest non-trivial divisors of composite n
    n = rng.choice([28, 35, 39, 45, 49, 51, 55, 65, 77, 81, 91])
    divs = [d for d in range(2, n) if n % d == 0]
    divs.sort()
    if len(divs) >= 2:
        ans = divs[-1] + divs[-2]
        desc = f"Нетривиальные делители `{n}`: `{divs}`. Два наибольших: `{divs[-2]}` и `{divs[-1]}`, сумма = `{ans}`."
    else:
        ans = divs[-1] * 2
        desc = f"Единственный нетривиальный делитель `{n}` — `{divs[0]}` (квадрат простого). Удвоенное значение = `{ans}`."
        return _task(
            "inf-12", "inf", "ege", "25", 3,
            f"Найдите сумму минимального и максимального нетривиальных делителей числа `{n}` (если делитель один — сложите его сам с собой).",
            str(ans),
            desc,
            [
                "Найди наименьший делитель `d ≥ 2` числа `N`.",
                "Тогда наибольший нетривиальный делитель равен `N // d`.",
                "Сложи найденную пару делителей.",
            ],
        )
    return _task(
        "inf-12", "inf", "ege", "25", 3,
        f"Найдите сумму двух **наибольших** нетривиальных делителей числа `{n}` (не считая `1` и `{n}`).",
        str(ans),
        desc,
        [
            "Выпиши делители, перебирая `d` от `2` до `⌊√N⌋`.",
            "Отсортируй список нетривиальных делителей по возрастанию.",
            "Сложи два последних элемента.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-10 (Анализ геометрических утверждений, КИМ 19)
# ---------------------------------------------------------------------------

_TRUE_STATEMENTS = [
    "Сумма углов любого треугольника равна 180°.",
    "Диагонали прямоугольника равны.",
    "Диагонали ромба взаимно перпендикулярны.",
    "Вписанный угол, опирающийся на диаметр, равен 90°.",
    "Любой равносторонний треугольник является равнобедренным.",
    "Средняя линия трапеции равна полусумме её оснований.",
    "Касательная к окружности перпендикулярна радиусу, проведённому в точку касания.",
    "Вертикальные углы равны.",
    "Через любые две различные точки плоскости можно провести ровно одну прямую.",
]

_FALSE_STATEMENTS = [
    "Сумма углов любого треугольника равна 360°.",
    "Диагонали любой трапеции равны.",
    "В любом параллелограмме диагонали взаимно перпендикулярны.",
    "Любой прямоугольник является квадратом.",
    "Площадь треугольника равна произведению его основания на высоту.",
    "Две прямые, параллельные третьей, перпендикулярны между собой.",
    "Существует треугольник со сторонами 1, 2 и 4.",
    "Смежные углы всегда равны между собой.",
    "Диагональ трапеции делит её на два равных треугольника.",
]


_REASONS = dict(zip(_TRUE_STATEMENTS + _FALSE_STATEMENTS, [
    "Проведи через вершину прямую параллельно противоположной стороне. Три угла вместе образуют развёрнутый угол.",
    "Обе диагонали являются гипотенузами треугольников с одинаковыми катетами.",
    "Каждая диагональ делит ромб на два равных треугольника. Вторая диагональ лежит на серединном перпендикуляре к первой.",
    "Угол опирается на полуокружность в 180° и равен половине этой величины.",
    "Если равны все три стороны, то равны и любые две из них.",
    "Диагональ делит среднюю линию на две средние линии треугольников, равные половинам оснований.",
    "Расстояние от центра до касательной равно радиусу. Кратчайший отрезок до прямой перпендикулярен ей.",
    "У каждого вертикального угла сумма с общим смежным углом равна 180°. Вычитаем один и тот же угол.",
    "Это свойство прямой на плоскости. Две различные точки однозначно задают прямую.",
    "У равностороннего треугольника три угла по 60°. Их сумма равна 180°.",
    "У прямоугольной трапеции с основаниями 2 и 4 и высотой 3 диагонали равны √13 и 5.",
    "В прямоугольнике 2 на 4 диагонали образуют острый и тупой углы при пересечении.",
    "Прямоугольник со сторонами 2 и 5 имеет четыре прямых угла и разные соседние стороны.",
    "При основании 4 и высоте 3 площадь равна 6. В формуле нужно разделить произведение на два.",
    "Три разные горизонтальные прямые параллельны друг другу и не пересекаются.",
    "Две меньшие стороны в сумме дают 3, что меньше третьей стороны 4. Треугольник не замкнётся.",
    "Углы 60° и 120° могут быть смежными. Их сумма равна 180°, а величины различны.",
    "Возьми трапецию с основаниями 2 и 4 и высотой 3. Диагональ даст площади 3 и 6. Равные треугольники имели бы равные площади.",
], strict=True))


def geometry_review(statement: str, answer: str) -> str | None:
    import re
    rows = re.findall(r"^([1-4])\) (.+)$", statement, re.MULTILINE)
    if len(rows) not in (3, 4) or any(t not in _REASONS or n != str(i) for i, (n, t) in enumerate(rows, 1)):
        return None
    if "".join(n for n, t in rows if t in _TRUE_STATEMENTS) != answer:
        return None
    parts = [f"{n}) {'Верно' if t in _TRUE_STATEMENTS else 'Неверно'}. {_REASONS[t]}" for n, t in rows]
    return "\n\n".join(parts + [f"Ответ **{answer}**."])


def _gen_oge_math10(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        t_pick = rng.sample(_TRUE_STATEMENTS, 1)
        f_pick = rng.sample(_FALSE_STATEMENTS, 2)
    elif difficulty == 2:
        t_pick = rng.sample(_TRUE_STATEMENTS, 2)
        f_pick = rng.sample(_FALSE_STATEMENTS, 1)
    else:
        t_pick = rng.sample(_TRUE_STATEMENTS, 2)
        f_pick = rng.sample(_FALSE_STATEMENTS, 2)

    items = [(s, True) for s in t_pick] + [(s, False) for s in f_pick]
    rng.shuffle(items)
    lines = [f"{i + 1}) {text}" for i, (text, _) in enumerate(items)]
    ans = "".join(str(i + 1) for i, (_, ok) in enumerate(items) if ok)
    return _task(
        "oge-math-10", "math", "oge", "19", difficulty,
        "Какие из следующих утверждений **верны**? В ответе запишите номера верных утверждений без пробелов и запятых в порядке возрастания:\n\n"
        + "\n".join(lines),
        ans,
        f"Верные утверждения под номерами `{', '.join(ans)}`. Остальные опровергаются базовыми свойствами фигур.",
        [
            "Проверяй каждое утверждение отдельно: ищи контрпример (вытянутый параллелограмм, прямоугольная трапеция и т. п.).",
            "Обращай внимание на слова-ловушки «любой», «всегда», «равны».",
            "Запиши номера верных пунктов подряд без пробелов в порядке возрастания.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-10 (Таблицы и последовательности, КИМ 14, 15)
# ---------------------------------------------------------------------------

def _gen_oge_inf10(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # Formula shift: =$A$1 + B1 copied down by k rows
        row_start = rng.randint(1, 3)
        shift = rng.randint(2, 5)
        row_end = row_start + shift
        a1 = rng.randint(5, 20)
        b_end = rng.randint(3, 15)
        ans = a1 + b_end
        return _task(
            "oge-inf-10", "inf", "oge", "14", 1,
            f"В электронной таблице в ячейку `C{row_start}` ввели формулу `=$A${row_start}+B{row_start}`, "
            f"а затем скопировали её в ячейку `C{row_end}`. "
            f"Чему равно значение в `C{row_end}`, если `A{row_start} = {a1}` и `B{row_end} = {b_end}`?",
            str(ans),
            f"Знак `$` закрепляет ссылку `$A${row_start}` (не меняется!), а `B{row_start}` сдвигается в `B{row_end}`. "
            f"Итог: `{a1} + {b_end} = {ans}`.",
            [
                "Символ `$` замораживает столбец и строку при копировании формулы.",
                f"Относительная ссылка `B{row_start}` сдвинется на `{shift}` строк вниз.",
                "Сложи значения `A` (закреплённой) и `B` (новой строки).",
            ],
        )
    if difficulty == 2:
        # COUNTIF / SUM on small list
        nums = [rng.randint(10, 99) for _ in range(rng.randint(6, 8))]
        thresh = rng.choice([40, 50, 60])
        mode = rng.choice(["count", "sum_mod"])
        if mode == "count":
            ans = sum(1 for x in nums if x > thresh)
            return _task(
                "oge-inf-10", "inf", "oge", "14", 2,
                f"В диапазоне `A1:A{len(nums)}` записаны числа: `{', '.join(map(str, nums))}`. "
                f"Какое число выведет формула `=СЧЁТЕСЛИ(A1:A{len(nums)}; \">{thresh}\")`?",
                str(ans),
                f"Числа строго больше `{thresh}`: `{[x for x in nums if x > thresh]}` — всего `{ans}`.",
                [
                    "Функция `СЧЁТЕСЛИ` считает количество ячеек, удовлетворяющих условию.",
                    f"Проверь каждое число: строго ли оно больше `{thresh}`?",
                    "Выпиши количество подходящих чисел.",
                ],
            )
        div = rng.choice([2, 3, 5])
        ans = sum(x for x in nums if x % div == 0)
        return _task(
            "oge-inf-10", "inf", "oge", "15", 2,
            f"Последовательность чисел: `{', '.join(map(str, nums))}`. "
            f"Найдите сумму всех чисел, кратных `{div}`.",
            str(ans),
            f"Кратные `{div}`: `{[x for x in nums if x % div == 0]}`. Сумма = `{ans}`.",
            [
                f"Проверь остаток `x % {div} == 0` для каждого элемента.",
                "Сложи только подходящие числа (если их нет — ответ 0).",
                "Перепроверь сложение ещё раз.",
            ],
        )
    # difficulty 3: relative + mixed reference sum with known grid
    a1, a2, b1, b2 = rng.randint(2, 9), rng.randint(2, 9), rng.randint(2, 9), rng.randint(2, 9)
    # Formula =$A1 + B$1 copied from C1 to D2 -> =$A2 + D$1... wait keep columns within A/B cleanly:
    # Copy from C1 to C2: =$A1 + B$1 -> =$A2 + B$1
    ans = a2 + b1
    return _task(
        "oge-inf-10", "inf", "oge", "14", 3,
        f"Даны значения: `A1 = {a1}`, `A2 = {a2}`, `B1 = {b1}`, `B2 = {b2}`. "
        f"В ячейку `C1` записали формулу `=$A1+B$1` и скопировали её в ячейку `C2`. "
        f"Какое число появится в `C2`?",
        str(ans),
        f"При копировании на строку вниз `1` → `2` меняется только незакреплённая строка: "
        f"`$A1` станет `$A2` (`{a2}`), а `B$1` останется `B$1` (`{b1}`). Итог: `{a2} + {b1} = {ans}`.",
        [
            "Проверь, перед чем стоит знак `$`: перед буквой (столбец) или перед цифрой (строка).",
            "Мы копируем **вниз** (`C1 → C2`), значит меняются только номера строк без `$`.",
            "Сложи найденные значения ячеек.",
        ],
    )


KIM44_GENERATORS: dict[str, Callable[[int, random.Random], dict[str, Any]]] = {
    "math-12": _gen_math12,
    "inf-12": _gen_inf12,
    "oge-math-10": _gen_oge_math10,
    "oge-inf-10": _gen_oge_inf10,
}
