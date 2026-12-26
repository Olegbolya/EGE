from __future__ import annotations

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
# ЕГЭ Математика: math-13 (Финансовая математика, КИМ 16)
# ---------------------------------------------------------------------------

def _gen_math13(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        s = rng.choice([100, 200, 300, 400, 500, 600, 800, 1000])
        r = rng.choice([10, 15, 20, 25])
        years = rng.choice([2, 3])
        if years == 2:
            if r in (15, 25):
                s = rng.choice([400, 800, 1200, 1600, 2000])
            total = s * (100 + r) * (100 + r) // 10000
        else:
            # keep exact integer via r=10 or r=20
            s = rng.choice([1000, 2000, 3000, 5000])
            r = rng.choice([10, 20])
            total = s * ((100 + r) ** 3) // (100 ** 3)
        return _task(
            "math-13", "math", "ege", "16", 1,
            f"На вклад положили `{s}` тыс. рублей под `{r}%` годовых с капитализацией (проценты начисляются каждый год на всю сумму). "
            f"Сколько тыс. рублей будет на счёте через `{years}` год(а)?",
            str(total),
            f"`S = {s} · (1 + {r}/100)^{years} = {total}` тыс. руб.",
            [
                f"Каждый год сумма умножается на коэффициент `1 + {r}/100`.",
                "Это сложный процент, а не простое прибавление одной и той же суммы.",
                f"Возведи коэффициент в степень `{years}` и умножь на `{s}`.",
            ],
        )
    if difficulty == 2:
        # Differentiated loan overpayment: r/100 * S * (n + 1) / (2 * n)... wait standard monthly/yearly uniform debt decrease:
        # Debt balances: S, S*(n-1)/n, ..., S/n. Sum of balances = S * (n + 1) / 2.
        # Overpayment = (r / 100) * S * (n + 1) / 2.
        n = rng.choice([3, 4, 5, 6, 8, 9, 10])
        r = rng.choice([10, 12, 15, 20])
        s_unit = 200 if r % 10 != 0 else 100
        s = rng.randint(2, 10) * s_unit
        while (r * s * (n + 1)) % 200 != 0:
            s += s_unit
        overpay = (r * s * (n + 1)) // 200
        return _task(
            "math-13", "math", "ege", "16", 2,
            f"Взяли кредит на сумму `{s}` тыс. рублей на `{n}` месяцев под `{r}%` в месяц. "
            f"Долг уменьшается равномерно каждый месяц. Найдите общую **переплату** (сумму всех начисленных процентов) в тыс. рублей.",
            str(overpay),
            f"Сумма остатков долга равна `S·(n+1)/2`. Переплата = `({r}/100) · {s} · ({n}+1) / 2 = {overpay}` тыс. руб.",
            [
                f"В первый месяц процент начисляется на `S`, во второй — на `S·({n-1})/{n}`, в последний — на `S/{n}`.",
                "Сложи эти остатки по формуле арифметической прогрессии: `S·(n + 1) / 2`.",
                f"Умножь сумму остатков на `{r}/100`.",
            ],
        )
    # difficulty 3: 2-year equal payment x: S*k^2 - x*(k + 1) = 0 -> pick x first and compute exact S
    r = rng.choice([10, 20, 25])
    # k = 1 + r/100
    if r == 10:
        # k = 11/10, k^2 = 121/100, k+1 = 21/10 -> x = S * 121 / 210
        m = rng.randint(2, 8)
        s = 210 * m
        x = 121 * m
    elif r == 20:
        # k = 6/5, k^2 = 36/25, k+1 = 11/5 -> x = S * 36 / 55
        m = rng.randint(2, 10)
        s = 55 * m
        x = 36 * m
    else:
        # r=25: k = 5/4, k^2 = 25/16, k+1 = 9/4 -> x = S * 25 / 36
        m = rng.randint(2, 10)
        s = 36 * m
        x = 25 * m
    return _task(
        "math-13", "math", "ege", "16", 3,
        f"Взяли кредит `{s}` тыс. рублей на `2` года под `{r}%` годовых. "
        f"Кредит погашается двумя **равными** ежегодными платежами. Найдите размер одного платежа (в тыс. рублей).",
        str(x),
        f"Уравнение: `({s}·k − x)·k − x = 0` ⇒ `x = {s}·k² / (k + 1) = {x}` тыс. руб.",
        [
            f"Обозначь ежегодный платёж за `x`, а множитель роста `k = 1 + {r}/100`.",
            "После 1-го года долг: `S·k − x`. После 2-го: `(S·k − x)·k − x = 0`.",
            "Вырази `x = S·k² / (k + 1)` и подставь числа.",
        ],
    )


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-13 (Обработка строк и цепочек, КИМ 24)
# ---------------------------------------------------------------------------

def _gen_inf13(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        alphabet = ["A", "B", "C"]
        s = "".join(rng.choices(alphabet, k=rng.randint(14, 18)))
        target = rng.choice(["A", "B", "C"])
        best = cur = 0
        for ch in s:
            if ch == target:
                cur += 1
                best = max(best, cur)
            else:
                cur = 0
        return _task(
            "inf-13", "inf", "ege", "24", 1,
            f"Дана строка `{s}`. Найдите **максимальное** количество идущих подряд символов `{target}`.",
            str(best),
            f"Проходим строку со счётчиком `cur`: самая длинная непрерывная серия `{target}` имеет длину `{best}`.",
            [
                f"Заведи `cur = 0` и `best = 0`. Если текущий символ равен `{target}` — увеличивай `cur`.",
                "Иначе сбрасывай `cur = 0`.",
                "После каждого шага обновляй `best = max(best, cur)`.",
            ],
        )
    if difficulty == 2:
        # Count occurrences of a non-overlapping pair pattern (e.g. 'AB')
        s = "".join(rng.choices(["A", "B", "C"], k=rng.randint(16, 22)))
        pat = rng.choice(["AB", "BC", "AC"])
        ans = s.count(pat)
        return _task(
            "inf-13", "inf", "ege", "24", 2,
            f"Дана строка `{s}`. Сколько раз в ней встречается подстрока `{pat}`?",
            str(ans),
            f"Команда `s.count('{pat}')` возвращает `{ans}`.",
            [
                f"Ищи подряд две буквы `{pat}` слева направо.",
                "Не забывай отмечать каждое найденное вхождение, чтобы не пропустить соседние.",
                f"Проверь в песочнице Python: `'{s}'.count('{pat}')`.",
            ],
        )
    # difficulty 3: longest substring without forbidden pair 'AB'
    s = "".join(rng.choices(["A", "B", "C"], k=rng.randint(16, 20)))
    bad = rng.choice(["AB", "BA", "CC"])
    if not s:
        best = 0
    else:
        cur = best = 1
        for i in range(1, len(s)):
            if s[i - 1] + s[i] == bad:
                cur = 1
            else:
                cur += 1
            if cur > best:
                best = cur
    return _task(
        "inf-13", "inf", "ege", "24", 3,
        f"Дана строка `{s}`. Найдите **максимальную длину** непрерывной подстроки, в которой **нет** пары символов `{bad}`.",
        str(best),
        f"При обнаружении `{bad}` текущая длина сбрасывается не в `0`, а в **`1`** (второй символ пары начинает новую цепочку!). Итог: `{best}`.",
        [
            f"Когда встречается пара `{bad}`, разрыв проходит **между** её двумя буквами.",
            "Поэтому текущая длина `cur` сбрасывается в **`1`**, а не в `0`!",
            "Прогони строку слева направо и найди максимум `cur`.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-11 (Текстовые задачи ч.2, КИМ 21)
# ---------------------------------------------------------------------------

def _gen_oge_math11(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        v_boat = rng.randint(12, 22)
        v_cur = rng.choice([2, 3, 4])
        t_down = rng.randint(2, 4)
        t_up = rng.randint(2, 4)
        dist = (v_boat + v_cur) * t_down + (v_boat - v_cur) * t_up
        return _task(
            "oge-math-11", "math", "oge", "21", 1,
            f"Собственная скорость лодки `{v_boat}` км/ч, скорость течения реки `{v_cur}` км/ч. "
            f"Лодка плыла `{t_down}` ч по течению и `{t_up}` ч против течения. Какой общий путь она прошла (в км)?",
            str(dist),
            f"По течению: `({v_boat}+{v_cur})·{t_down} = {(v_boat+v_cur)*t_down}` км. "
            f"Против: `({v_boat}-{v_cur})·{t_up} = {(v_boat-v_cur)*t_up}` км. Итого: `{dist}` км.",
            [
                "По течению скорости складываются, против течения — вычитаются.",
                "Посчитай два участка пути отдельно.",
                "Сложи оба расстояния.",
            ],
        )
    if difficulty == 2:
        # Joint work exact integer T: t1 = T*(k+1), t2 = T*(k+1)/k
        pairs = [(6, 3, 2), (6, 12, 4), (10, 15, 6), (12, 24, 8), (15, 30, 10), (12, 4, 3), (20, 5, 4), (18, 9, 6)]
        t1, t2, ans = rng.choice(pairs)
        return _task(
            "oge-math-11", "math", "oge", "21", 2,
            f"Первый рабочий выполняет задание за `{t1}` ч, а второй — за `{t2}` ч. "
            f"За сколько часов они выполнят это задание, работая вместе?",
            str(ans),
            f"`1/{t1} + 1/{t2} = 1/{ans}` ⇒ вместе справятся за `{ans}` ч.",
            [
                f"За 1 час первый делает `1/{t1}` работы, второй — `1/{t2}`.",
                "Сложи эти две доли и приведи к несократимой дроби.",
                "Переверни дробь, чтобы получить общее время.",
            ],
        )
    # difficulty 3: mixing two solutions with exact integer percentage
    c1, c2 = 10, 40
    m1 = rng.choice([2, 3, 4, 5]) * 100
    m2 = m1 * 2
    ans = (m1 * c1 + m2 * c2) // (m1 + m2)  # always 30%
    if rng.random() < 0.5:
        c1, c2 = 10, 50
        m1 = rng.choice([1, 2, 3, 4]) * 100
        m2 = m1 * 3
        ans = (m1 * c1 + m2 * c2) // (m1 + m2)  # always 40%
    return _task(
        "oge-math-11", "math", "oge", "21", 3,
        f"Смешали `{m1}` г `{c1}%`-ного раствора соли и `{m2}` г `{c2}%`-ного раствора соли. "
        f"Какова концентрация соли (в процентах) в получившемся растворе?",
        str(ans),
        f"Масса соли: `{(m1*c1 + m2*c2)//100}` г. Общая масса: `{m1 + m2}` г. "
        f"Концентрация: `{ans}%`.",
        [
            "Найди массу чистой соли в каждом растворе отдельно (`m · p / 100`).",
            "Сложи массы соли и сложи общие массы растворов.",
            "Раздели массу соли на общую массу и умножь на 100%.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-11 (Последовательности с условиями, КИМ 13, 15)
# ---------------------------------------------------------------------------

def _gen_oge_inf11(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        nums = [rng.randint(10, 80) for _ in range(7)]
        div = rng.choice([2, 3, 4, 5])
        cands = [x for x in nums if x % div == 0]
        while not cands:
            nums = [rng.randint(10, 80) for _ in range(7)]
            cands = [x for x in nums if x % div == 0]
        ans = min(cands)
        return _task(
            "oge-inf-11", "inf", "oge", "15", 1,
            f"Дана последовательность: `{', '.join(map(str, nums))}`. "
            f"Найдите **минимальное** число, кратное `{div}`.",
            str(ans),
            f"Кратные `{div}`: `{cands}`. Минимальное из них — `{ans}`.",
            [
                f"Выпиши только те числа, которые делятся на `{div}` без остатка.",
                "Выбери самое маленькое число из выписанных.",
                "Проверь, что оно действительно входит в исходный список.",
            ],
        )
    if difficulty == 2:
        nums = [rng.randint(10, 60) for _ in range(8)]
        ans = sum(1 for x in nums if x % 2 == 0 and x % 10 == 4)
        if ans == 0:
            nums[0] = 24
            nums[3] = 44
            ans = sum(1 for x in nums if x % 2 == 0 and x % 10 == 4)
        return _task(
            "oge-inf-11", "inf", "oge", "15", 2,
            f"Дана последовательность: `{', '.join(map(str, nums))}`. "
            f"Сколько чисел в ней **одновременно** чётные и оканчиваются на `4`?",
            str(ans),
            f"Подходят числа `{[x for x in nums if x % 10 == 4]}` — всего `{ans}`.",
            [
                "Любое число, оканчивающееся на `4`, уже автоматически чётное.",
                "Проверь последнюю цифру каждого элемента через `x % 10 == 4`.",
                "Посчитай количество подходящих чисел.",
            ],
        )
    # difficulty 3: count numbers divisible by a OR b (avoid double count)
    nums = [rng.randint(5, 50) for _ in range(8)]
    a, b = rng.choice([(3, 5), (2, 7), (3, 4)])
    matched = [x for x in nums if x % a == 0 or x % b == 0]
    ans = len(matched)
    return _task(
        "oge-inf-11", "inf", "oge", "15", 3,
        f"Дана последовательность: `{', '.join(map(str, nums))}`. "
        f"Сколько чисел делятся на `{a}` **или** на `{b}`?",
        str(ans),
        f"Подходящие числа (без двойного подсчёта кратных `{a*b}`): `{matched}` — всего `{ans}`.",
        [
            f"Проверяй условие `(x % {a} == 0) or (x % {b} == 0)`.",
            "Число, которое делится сразу на оба делителя, считается **один** раз!",
            "Выпиши итоговое количество.",
        ],
    )


KIM48_GENERATORS: dict[str, Callable[[int, random.Random], dict[str, Any]]] = {
    "math-13": _gen_math13,
    "inf-13": _gen_inf13,
    "oge-math-11": _gen_oge_math11,
    "oge-inf-11": _gen_oge_inf11,
}
