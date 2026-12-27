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
# ЕГЭ Математика: math-14 (Параметр: базовые приёмы, КИМ 18)
# ---------------------------------------------------------------------------

def _gen_math14(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        k = rng.randint(2, 20)
        c = k * k
        return _task(
            "math-14", "math", "ege", "18", 1,
            f"Найдите **положительное** значение параметра `a`, при котором уравнение `x² + ax + {c} = 0` имеет ровно один корень.",
            str(2 * k),
            f"Ровно один корень ⇔ `D = a² − 4·{c} = 0` ⇒ `a² = {4 * c}` ⇒ положительный ответ `a = {2 * k}`.",
            [
                "Уравнение имеет ровно один корень, когда дискриминант `D = 0`.",
                f"Составь уравнение `a² − 4·{c} = 0`.",
                "Выбери положительный корень.",
            ],
        )
    if difficulty == 2:
        # Tangency of line y = kx + a with parabola y = x^2 + bx: x^2 + (b-k)x - a = 0 -> D = (b-k)^2 + 4a = 0
        m = rng.choice([2, 4, 6, 8])
        k = rng.randint(1, 5)
        b = k + m  # b - k = m (even)
        a_ans = -(m * m) // 4
        return _task(
            "math-14", "math", "ege", "18", 2,
            f"При каком значении параметра `a` прямая `y = {k}x + a` касается параболы `y = x² + {b}x`?",
            str(a_ans),
            f"Приравниваем: `x² + {m}x − a = 0`. Касание ⇔ `D = {m}² + 4a = 0` ⇒ `a = {a_ans}`.",
            [
                "Приравняй правые части уравнений прямой и параболы.",
                "Перенеси всё влево — получишь квадратное уравнение с параметром `a`.",
                "Условие касания равносильно `D = 0`.",
            ],
        )
    # difficulty 3: even function x^2 - 2k|x| + c = a has minimum value c - k^2 at |x| = k (gives exactly 2 roots)
    k = rng.randint(2, 12)
    c = rng.randint(-6, 12)
    shift_str = f" + {c}" if c > 0 else (f" − {abs(c)}" if c < 0 else "")
    ans_val = c - k * k
    return _task(
        "math-14", "math", "ege", "18", 3,
        f"При каком наименьшем значении параметра `a` уравнение `x² − {2 * k}|x|{shift_str} = a` имеет ровно `2` различных корня? "
        f"(Подсказка: построй график функции `f(x) = x² − {2 * k}|x|{shift_str}` и проведи горизонталь `y = a`.)",
        str(ans_val),
        f"На минимумах при `x = ±{k}` значение `f = {k}² − {2*k}·{k}{shift_str} = {ans_val}`. При `a = {ans_val}` горизонталь касается обеих впадин — ровно `2` корня!",
        [
            "Функция `f(x)` чётна, поэтому её график симметричен относительно оси `Y`.",
            f"Найди вершину правой параболы `x² − {2*k}x{shift_str}` при `x ≥ 0`: это `x = {k}`.",
            "Посчитай значение `y` в этой вершине — при нём горизонталь касается ровно двух точек.",
        ],
    )


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-14 (Жадные алгоритмы и префиксные суммы, КИМ 26, 27)
# ---------------------------------------------------------------------------

def _gen_inf14(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        sizes = sorted([rng.randint(5, 35) for _ in range(rng.randint(6, 8))])
        cap = sum(sizes[:3]) + rng.randint(1, 15)
        used = cnt = 0
        for s in sizes:
            if used + s <= cap:
                used += s
                cnt += 1
            else:
                break
        shuffled = sizes[:]
        rng.shuffle(shuffled)
        return _task(
            "inf-14", "inf", "ege", "26", 1,
            f"Свободно `{cap}` ГБ на диске. Размеры файлов: `{', '.join(map(str, shuffled))}`. "
            f"Какое **максимальное количество** файлов можно сохранить?",
            str(cnt),
            f"Жадный алгоритм: сортируем по возрастанию `{sizes}` и берём самые маленькие, пока сумма ≤ `{cap}`. Помещается `{cnt}` файлов (`{used}` ГБ).",
            [
                "Чтобы уместить максимум штук, сначала бери самые маленькие файлы!",
                "Отсортируй список по возрастанию.",
                f"Складывай по порядку, пока сумма не превысит `{cap}`.",
            ],
        )
    if difficulty == 2:
        arr = [rng.randint(-5, 12) for _ in range(7)]
        l_idx = rng.randint(1, 3)
        r_idx = rng.randint(l_idx + 2, 6)
        # 1-based inclusive sum
        ans = sum(arr[l_idx - 1 : r_idx])
        return _task(
            "inf-14", "inf", "ege", "27", 2,
            f"Дан массив (нумерация с `1`): `{', '.join(map(str, arr))}`. "
            f"Найдите сумму элементов на отрезке с `{l_idx}`-го по `{r_idx}`-й включительно (как `pref[{r_idx}] − pref[{l_idx - 1}]`).",
            str(ans),
            f"Элементы `[{l_idx}..{r_idx}]`: `{arr[l_idx-1:r_idx]}`. Сумма равна `{ans}`.",
            [
                "Выдели нужные элементы по индексам, начиная счёт с единицы.",
                f"Помни формулу префиксных сумм: `pref[{r_idx}] − pref[{l_idx - 1}]`.",
                "Аккуратно сложи с учётом знаков минус.",
            ],
        )
    # difficulty 3: maximum sum of TWO elements divisible by m
    m = rng.choice([3, 4, 5])
    arr = [rng.randint(5, 45) for _ in range(8)]
    best = -1
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            s = arr[i] + arr[j]
            if s % m == 0 and s > best:
                best = s
    while best == -1:
        arr = [rng.randint(5, 45) for _ in range(8)]
        for i in range(len(arr)):
            for j in range(i + 1, len(arr)):
                s = arr[i] + arr[j]
                if s % m == 0 and s > best:
                    best = s
    return _task(
        "inf-14", "inf", "ege", "27", 3,
        f"Дан набор чисел: `{', '.join(map(str, arr))}`. "
        f"Найдите **максимальную сумму пары** различных элементов, кратную `{m}`.",
        str(best),
        f"Группируя по остаткам от деления на `{m}` (или перебирая пары), получаем максимум `{best}`.",
        [
            f"Два числа дают сумму, кратную `{m}`, если сумма их остатков от деления на `{m}` равна `0` или `{m}`.",
            "Выпиши самые большие числа для каждого остатка.",
            "Сложи лучшую допустимую пару.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-12 (Уравнения и выражения части 2, КИМ 20)
# ---------------------------------------------------------------------------

def _gen_oge_math12(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # Biquadratic x^4 - (a^2 + b^2)x^2 + a^2*b^2 = 0, ask largest root
        a = rng.randint(1, 3)
        b = rng.randint(a + 1, 5)
        b_coef = -(a * a + b * b)
        c_coef = a * a * b * b
        return _task(
            "oge-math-12", "math", "oge", "20", 1,
            f"Решите биквадратное уравнение `x⁴ − {abs(b_coef)}x² + {c_coef} = 0`. В ответе укажите **наибольший** корень.",
            str(b),
            f"Замена `t = x²`: `t₁ = {a*a}`, `t₂ = {b*b}`. Корни: `±{a}`, `±{b}`. Наибольший — `{b}`.",
            [
                "Сделай замену `t = x²` (учти `t ≥ 0`).",
                "Реши квадратное уравнение по Виету.",
                "Извлеки квадратные корни с `±` и выбери наибольший.",
            ],
        )
    if difficulty == 2:
        # Evaluate (x^2 - a^2) / (x - a) at x = x0 (always x0 + a)
        a = rng.randint(2, 9)
        x0 = rng.randint(10, 30)
        ans = x0 + a
        return _task(
            "oge-math-12", "math", "oge", "20", 2,
            f"Упростите выражение `(x² − {a*a}) / (x − {a})` и найдите его значение при `x = {x0}`.",
            str(ans),
            f"`(x − {a})(x + {a}) / (x − {a}) = x + {a}` (при `x ≠ {a}`). При `x = {x0}` получаем `{ans}`.",
            [
                "Разложи числитель по формуле разности квадратов.",
                f"Сократи одинаковый множитель `(x − {a})`.",
                f"Подставь `x = {x0}` в оставшееся выражение.",
            ],
        )
    # difficulty 3: cubic by grouping: x^3 + a*x^2 - b^2*x - a*b^2 = (x + a)(x - b)(x + b) = 0
    a = rng.randint(2, 7)
    b = rng.randint(1, 5)
    # roots: -a, -b, b; sum of roots = -a
    return _task(
        "oge-math-12", "math", "oge", "20", 3,
        f"Решите уравнение методом группировки: `x³ + {a}x² − {b*b}x − {a*b*b} = 0`. "
        f"В ответе укажите **сумму** всех различных корней.",
        str(-a if b != a else -a),
        f"`x²(x + {a}) − {b*b}(x + {a}) = (x + {a})(x² − {b*b}) = 0`. "
        f"Корни: `−{a}`, `−{b}`, `{b}`. Сумма равна `−{a}` (если `b = a`, всё равно проверь уникальные корни!).",
        [
            "Сгруппируй первые два слагаемых и последние два слагаемых.",
            f"Вынеси `x²` из первой пары и `−{b*b}` из второй пары.",
            "Найди корни каждого множителя (убедись, нет ли совпадений!) и сложи их.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-12 (Робот и агрегаты таблиц, КИМ 13, 15)
# ---------------------------------------------------------------------------

def _gen_oge_inf12(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        right = rng.randint(3, 8)
        down = rng.randint(2, 6)
        ans = right + down + 1  # painting start, each step along L-path
        return _task(
            "oge-inf-12", "inf", "oge", "15", 1,
            f"Исполнитель Робот находится в левом верхнем углу пустого поля. "
            f"Он выполняет: `закрасить`, затем `{right}` раз (`вправо; закрасить`), затем `{down}` раз (`вниз; закрасить`). "
            f"Сколько **всего** клеток окажется закрашено?",
            str(ans),
            f"Стартовая клетка (`1`) + `{right}` новых клеток справа + `{down}` новых клеток снизу = `{ans}`.",
            [
                "Не забудь самую первую закрашенную клетку до циклов!",
                "Траектория образует угол без самопересечений.",
                f"Сложи `1 + {right} + {down}`.",
            ],
        )
    if difficulty == 2:
        nums = [rng.randint(10, 90) for _ in range(5)]
        mode = rng.choice(["min", "max"])
        ans = min(nums) if mode == "min" else max(nums)
        fn = "МИН" if mode == "min" else "МАКС"
        return _task(
            "oge-inf-12", "inf", "oge", "14", 2,
            f"В ячейках `B1:B5` записаны числа: `{', '.join(map(str, nums))}`. "
            f"Какое значение вернёт формула `={fn}(B1:B5)`?",
            str(ans),
            f"Функция `{fn}` выбирает {'наименьшее' if mode == 'min' else 'наибольшее'} число из диапазона: `{ans}`.",
            [
                f"Вспомни, что делает функция `{fn}`.",
                "Сравни все пять чисел по очереди.",
                "Запиши ответ.",
            ],
        )
    # difficulty 3: exact integer average (СРЗНАЧ)
    avg = rng.randint(15, 45)
    deltas = rng.sample([-10, -6, -4, -2, 0, 2, 4, 6, 10], 5)
    # ensure sum of deltas == 0
    deltas[-1] = -sum(deltas[:-1])
    nums = [avg + d for d in deltas]
    ans = sum(nums) // len(nums)
    assert sum(nums) % len(nums) == 0
    return _task(
        "oge-inf-12", "inf", "oge", "14", 3,
        f"В диапазоне `A1:A5` записаны числа: `{', '.join(map(str, nums))}`. "
        f"Чему равно значение формулы `=СРЗНАЧ(A1:A5)`?",
        str(ans),
        f"Сумма равна `{sum(nums)}`, делим на `5` ячеек ⇒ `СРЗНАЧ = {ans}`.",
        [
            "Функция `СРЗНАЧ` вычисляет обычное среднее арифметическое.",
            "Сложи все пять чисел.",
            "Раздели сумму на 5.",
        ],
    )


KIM52_GENERATORS: dict[str, Callable[[int, random.Random], dict[str, Any]]] = {
    "math-14": _gen_math14,
    "inf-14": _gen_inf14,
    "oge-math-12": _gen_oge_math12,
    "oge-inf-12": _gen_oge_inf12,
}
