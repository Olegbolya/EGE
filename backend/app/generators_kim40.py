from __future__ import annotations

import itertools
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


# ---------------------------------------------------------------------------
# Helpers for Fano prefix trees and unambiguous decoding
# ---------------------------------------------------------------------------

def _is_prefix_free(codes: list[str]) -> bool:
    for i, a in enumerate(codes):
        for j, b in enumerate(codes):
            if i != j and b.startswith(a):
                return False
    return True


def _shortest_free_fano_code(codes: list[str], max_len: int = 5) -> str:
    """Return lexicographically smallest binary codeword of minimum length preserving prefix-free property."""
    for length in range(1, max_len + 1):
        for bits in itertools.product("01", repeat=length):
            cand = "".join(bits)
            if _is_prefix_free(codes + [cand]):
                return cand
    raise RuntimeError("No free Fano code found")


def _min_total_fano_bits(used_codes: list[str], free_weights: list[int]) -> int:
    """Minimum total bit length for remaining symbols with given frequencies under Fano condition."""
    # Enumerate valid leaf assignments using Kraft tree expansion for small trees (len(free_weights) <= 3).
    prefix_depth = max(len(c) for c in used_codes)
    # Build set of free maximal subtrees (represented as depths).
    def _free_depths(prefix: str) -> list[int]:
        if prefix in used_codes:
            return []
        if any(c.startswith(prefix) for c in used_codes):
            return _free_depths(prefix + "0") + _free_depths(prefix + "1")
        return [len(prefix)]

    depths = _free_depths("")
    k = len(free_weights)
    # Split free nodes until we have at least k leaves, tracking smallest sums.
    # For small k (2 or 3) we split the shallowest node(s) exhaustively up to depth prefix_depth + 2.
    best = 10**9
    weights_sorted = sorted(free_weights, reverse=True)

    def _dfs(cur_depths: list[int]) -> None:
        nonlocal best
        if len(cur_depths) >= k:
            ds = sorted(cur_depths)[:k]
            cost = sum(w * d for w, d in zip(weights_sorted, ds))
            if cost < best:
                best = cost
            if len(cur_depths) >= k + 2:
                return
        if len(cur_depths) >= k + 1:
            return
        # Split each distinct depth once
        seen: set[int] = set()
        for i, d in enumerate(cur_depths):
            if d in seen or d >= prefix_depth + 2:
                continue
            seen.add(d)
            nxt = cur_depths[:i] + cur_depths[i + 1 :] + [d + 1, d + 1]
            _dfs(nxt)

    _dfs(depths)
    return best


def _count_decodings(encoded: str, code_map: dict[str, str], limit: int = 5) -> list[str]:
    results: list[str] = []

    def _bt(pos: int, acc: list[str]) -> None:
        if len(results) >= limit:
            return
        if pos == len(encoded):
            results.append("".join(acc))
            return
        for sym, code in code_map.items():
            if encoded.startswith(code, pos):
                acc.append(sym)
                _bt(pos + len(code), acc)
                acc.pop()

    _bt(0, [])
    return results


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-10 (Прикладные задачи с формулами, КИМ 9)
# ---------------------------------------------------------------------------

def _gen_math10(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        a = rng.randint(150, 450)
        b = rng.choice([25, 40, 50, 60, 75, 80, 120])
        n = rng.randint(4, 15)
        total = a + b * n
        return _task(
            "math-10", "math", "ege", "9", 1,
            f"Стоимость заказа считается по формуле `C = {a} + {b}·n`, где `n` — количество деталей. "
            f"Сколько деталей можно заказать ровно на `{total}` рублей?",
            str(n),
            f"Подставляем `C = {total}`: `{total} = {a} + {b}·n` ⇒ `{b}·n = {total - a}` ⇒ `n = {n}`.",
            [
                "Сначала подставь известное значение стоимости `C` в формулу.",
                f"Вычти фиксированную часть `{a}` из обеих частей.",
                f"Раздели `{total - a}` на `{b}`.",
            ],
        )
    if difficulty == 2:
        # s = v0 * t + a * t^2 / 2, find s or v0
        t = rng.randint(2, 8)
        a = rng.choice([2, 4, 6])
        v0 = rng.randint(3, 18)
        s = v0 * t + (a * t * t) // 2
        if rng.random() < 0.5:
            return _task(
                "math-10", "math", "ege", "9", 2,
                f"Путь тела задаётся формулой `s = v₀·t + a·t² / 2`. "
                f"Найдите путь `s` (в метрах), если `v₀ = {v0}` м/с, `a = {a}` м/с², `t = {t}` с.",
                str(s),
                f"`s = {v0}·{t} + {a}·{t}²/2 = {v0 * t} + {(a * t * t) // 2} = {s}` м.",
                [
                    "Возведи время `t` в квадрат до умножения на `a`.",
                    f"Посчитай отдельно `v₀·t = {v0 * t}` и `a·t² / 2`.",
                    "Сложи оба слагаемых.",
                ],
            )
        return _task(
            "math-10", "math", "ege", "9", 2,
            f"Путь тела задаётся формулой `s = v₀·t + a·t² / 2`. "
            f"Найдите начальную скорость `v₀` (в м/с), если `s = {s}` м, `a = {a}` м/с², `t = {t}` с.",
            str(v0),
            f"`{s} = v₀·{t} + {a}·{t * t}/2 = v₀·{t} + {(a * t * t) // 2}` ⇒ `v₀·{t} = {v0 * t}` ⇒ `v₀ = {v0}` м/с.",
            [
                "Сначала вычисли числовое слагаемое `a·t² / 2`.",
                f"Вычти его из `s = {s}`.",
                f"Раздели остаток на `t = {t}`.",
            ],
        )
    # difficulty 3: Q = I^2 * R * t, find I (integer)
    i_val = rng.randint(2, 9)
    r_val = rng.choice([2, 3, 4, 5, 6, 8, 10])
    t_val = rng.choice([2, 3, 4, 5, 10])
    q_val = i_val * i_val * r_val * t_val
    return _task(
        "math-10", "math", "ege", "9", 3,
        f"Количество теплоты определяется по закону Джоуля — Ленца `Q = I²·R·t`. "
        f"Найдите силу тока `I` (в амперах, `I > 0`), если `Q = {q_val}` Дж, `R = {r_val}` Ом, `t = {t_val}` с.",
        str(i_val),
        f"`I² = Q / (R·t) = {q_val} / ({r_val}·{t_val}) = {i_val * i_val}` ⇒ `I = {i_val}` А.",
        [
            "Вырази `I²` через `Q`, `R` и `t`.",
            f"Посчитай знаменатель `R·t = {r_val * t_val}` и раздели на него `Q`.",
            "Извлеки положительный квадратный корень из полученного числа.",
        ],
    )


# ---------------------------------------------------------------------------
# ЕГЭ Математика: math-11 (Графики функций по коэффициентам, КИМ 11)
# ---------------------------------------------------------------------------

def _gen_math11(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        k = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
        b = rng.randint(-6, 6)
        x1 = rng.randint(-3, 0)
        x2 = x1 + rng.randint(1, 4)
        y1, y2 = k * x1 + b, k * x2 + b
        x0 = rng.randint(4, 9)
        y0 = k * x0 + b
        return _task(
            "math-11", "math", "ege", "11", 1,
            f"График линейной функции `f(x) = kx + b` проходит через точки `({x1}; {y1})` и `({x2}; {y2})`. "
            f"Найдите `f({x0})`.",
            str(y0),
            f"`k = ({y2} − {y1}) / ({x2} − {x1}) = {k}`. "
            f"`b = {y1} − ({k})·({x1}) = {b}`. "
            f"`f({x0}) = {k}·{x0} + ({b}) = {y0}`.",
            [
                "Угловой коэффициент `k` — это отношение приращения `y` к приращению `x`.",
                "После нахождения `k` подставь любую из двух точек, чтобы вычислить `b`.",
                f"Подставь `x = {x0}` в найденную формулу `f(x) = kx + b`.",
            ],
        )
    if difficulty == 2:
        # Hyperbola f(x) = k / x + a
        k = rng.choice([-6, -4, -3, 3, 4, 6])
        a = rng.randint(-4, 4)
        divs = [d for d in [-6, -3, -2, -1, 1, 2, 3, 6] if k % d == 0]
        x1 = rng.choice(divs)
        x2 = rng.choice([d for d in divs if d != x1])
        y1 = k // x1 + a
        y2 = k // x2 + a
        x0 = rng.choice([d for d in divs if d not in (x1, x2)])
        y0 = k // x0 + a
        return _task(
            "math-11", "math", "ege", "11", 2,
            f"График гиперболы `f(x) = k/x + a` проходит через точки `({x1}; {y1})` и `({x2}; {y2})`. "
            f"Найдите `f({x0})`.",
            str(y0),
            f"Вычитая уравнения: `k·(1/{x1} − 1/{x2}) = {y1 - y2}` ⇒ `k = {k}`, `a = {a}`. "
            f"`f({x0}) = {k}/{x0} + ({a}) = {y0}`.",
            [
                "Запиши систему из двух уравнений: `y₁ = k/x₁ + a` и `y₂ = k/x₂ + a`.",
                "Вычти одно уравнение из другого, чтобы убрать `a` и найти `k`.",
                f"Затем найди `a` и вычисли `f({x0})`.",
            ],
        )
    # difficulty 3: parabola f(x) = a*x^2 + b*x + c via vertex (xv, yv) and point (xp, yp)
    a = rng.choice([-2, -1, 1, 2])
    xv = rng.randint(-3, 3)
    yv = rng.randint(-5, 5)
    dx = rng.choice([1, 2])
    xp = xv + dx
    yp = a * dx * dx + yv
    x0 = xv - rng.choice([1, 2, 3])
    y0 = a * (x0 - xv) ** 2 + yv
    return _task(
        "math-11", "math", "ege", "11", 3,
        f"Вершина параболы `f(x) = ax² + bx + c` находится в точке `({xv}; {yv})`, "
        f"а сама парабола проходит через точку `({xp}; {yp})`. Найдите `f({x0})`.",
        str(y0),
        f"В вершинном виде `f(x) = a(x − {xv})² + ({yv})`. "
        f"Подставляем `({xp}; {yp})`: `{yp} = a·{dx}² + ({yv})` ⇒ `a = {a}`. "
        f"Тогда `f({x0}) = {a}·({x0 - xv})² + ({yv}) = {y0}`.",
        [
            "Удобнее всего записать параболу через координаты вершины: `f(x) = a(x − x₀)² + y₀`.",
            "Подставь координаты известной точки, чтобы найти старший коэффициент `a`.",
            f"Теперь просто вычисли значение `f({x0})` по найденному коэффициенту `a`.",
        ],
    )


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-10 (Условие Фано и префиксные коды, КИМ 4)
# ---------------------------------------------------------------------------

def _random_fano_tree_codes(letters: list[str], rng: random.Random) -> dict[str, str]:
    """Build a valid prefix-free binary code table with >= 1 free subtree remaining."""
    leaves = ["0", "1"]
    # Expand randomly until we have len(letters) + 1 or +2 leaves so free codes exist
    target_leaves = len(letters) + rng.choice([1, 2])
    safety = 0
    while len(leaves) < target_leaves and safety < 30:
        safety += 1
        expandable = [lf for lf in leaves if len(lf) < 4]
        if not expandable:
            break
        pick = rng.choice(expandable)
        leaves.remove(pick)
        leaves.extend([pick + "0", pick + "1"])
    rng.shuffle(leaves)
    chosen = sorted(leaves[: len(letters)], key=lambda c: (len(c), c))
    assigned = list(chosen)
    if rng.random() < 0.35:
        rng.shuffle(assigned)
    return dict(zip(letters, assigned))


def _gen_inf10(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        alphabet_choice = rng.choice([
            ["А", "Б", "В", "Г"],
            ["К", "Л", "М", "Н"],
            ["П", "Р", "С", "Т"],
            ["Е", "Ж", "З", "И"],
        ])
        used_letters, target_letter = alphabet_choice[:3], alphabet_choice[3]
        table = _random_fano_tree_codes(used_letters, rng)
        ans = _shortest_free_fano_code(list(table.values()))
        pairs = ", ".join(f"`{k} = {v}`" for k, v in table.items())
        t_obj = _task(
            "inf-10", "inf", "ege", "4", 1,
            f"По прямому условию Фано закодированы буквы: {pairs}. "
            f"Укажите **наименьшее** (по длине, а при равенстве — числовому значению) двоичное кодовое слово для буквы `{target_letter}`.",
            ans,
            f"Проверяем дерево префиксов: заняты {pairs}. "
            f"Самый короткий и лексикографически минимальный свободный код — `{ans}`.",
            [
                "Построй двоичное дерево, где левая ветка — `0`, а правая — `1`.",
                "Отметь листья для уже занятых букв — ниже них спускаться нельзя.",
                "Найди самую высокую свободную вершину; при равной глубине бери меньшее двоичное число.",
            ],
        )
        t_obj["answer_type"] = "digit_string"
        return t_obj
    if difficulty == 2:
        alphabet_choice = rng.choice([
            ["А", "Б", "В", "Г", "Д"],
            ["К", "Л", "М", "Н", "О"],
            ["П", "Р", "С", "Т", "У"],
            ["В", "Г", "Д", "Е", "Ж"],
        ])
        used_letters, target_letter = alphabet_choice[:4], alphabet_choice[4]
        table = _random_fano_tree_codes(used_letters, rng)
        min_code = _shortest_free_fano_code(list(table.values()))
        pairs = ", ".join(f"`{k} = {v}`" for k, v in table.items())
        t_obj = _task(
            "inf-10", "inf", "ege", "4", 2,
            f"Для передачи букв {', '.join(alphabet_choice)} используется префиксный код (прямое условие Фано). "
            f"Известны коды: {pairs}. Какова **минимальная длина** кодового слова для буквы `{target_letter}`?",
            str(len(min_code)),
            f"В двоичном дереве свободно слово `{min_code}`, его длина равна `{len(min_code)}`.",
            [
                "Выпиши все занятые коды и отметь их в двоичном дереве.",
                "Считай свободной только ту вершину, которая не является префиксом занятого кода и сама не содержит занятый префикс.",
                "В ответе укажи именно **длину** найденного кода, а не само слово.",
            ],
        )
        t_obj["answer_type"] = "integer"
        return t_obj
    # difficulty 3: minimum total bit length for 2 remaining letters with frequencies
    table = _random_fano_tree_codes(["А", "Б", "В"], rng)
    w1 = rng.randint(4, 15)
    w2 = rng.randint(1, w1 - 1)
    ans = _min_total_fano_bits(list(table.values()), [w1, w2])
    pairs = ", ".join(f"`{k} = {v}`" for k, v in table.items())
    t_obj = _task(
        "inf-10", "inf", "ege", "4", 3,
        f"Алфавит состоит из 5 букв: А, Б, В, Г, Д. Код удовлетворяет прямому условию Фано. "
        f"Коды первых трёх букв: {pairs}. В сообщении буква `Г` встречается `{w1}` раз, буква `Д` — `{w2}` раз. "
        f"Какое **наименьшее суммарное количество бит** нужно для кодирования всех вхождений букв `Г` и `Д`?",
        str(ans),
        f"Оптимальное распределение свободных узлов дерева (более частой букве `Г` даём самый короткий свободный код) "
        f"даёт минимум `{ans}` бит.",
        [
            "Найди все свободные вершины в двоичном дереве после размещения А, Б, В.",
            "Если свободна только одна вершина — её нужно разветвить на `0` и `1`.",
            "Назначь более короткий код букве с большей частотой и посчитай `w₁·d₁ + w₂·d₂`.",
        ],
    )
    t_obj["answer_type"] = "integer"
    return t_obj


# ---------------------------------------------------------------------------
# ЕГЭ Информатика: inf-11 (Автоматы и двоичная запись, КИМ 5)
# ---------------------------------------------------------------------------

def _auto_parity(n: int) -> int:
    b = bin(n)[2:]
    b += str(b.count("1") % 2)
    b += str(b.count("1") % 2)
    return int(b, 2)


def _auto_last2(n: int) -> int:
    b = bin(n)[2:]
    if n % 2 == 0:
        b = "10" + b
    else:
        b = "1" + b + "01"
    return int(b, 2)


def _gen_inf11(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        n = rng.randint(5, 25)
        r = _auto_parity(n)
        return _task(
            "inf-11", "inf", "ege", "5", 1,
            f"Алгоритм строит двоичную запись числа `N`, дважды дописывает справа бит чётности "
            f"(остаток от деления текущей суммы цифр на 2) и переводит результат `R` в десятичную систему. "
            f"Чему равно `R` при `N = {n}`?",
            str(r),
            f"`{n}₁₀ = {bin(n)[2:]}₂`. После первого шага дописываем `{bin(n)[2:].count('1') % 2}`, "
            f"после второго — `{(bin(n)[2:].count('1') + (bin(n)[2:].count('1') % 2)) % 2}`. "
            f"Итоговое число `{bin(r)[2:]}₂ = {r}₁₀`.",
            [
                f"Переведи `N = {n}` в двоичную систему.",
                "Посчитай количество единиц; допиши остаток от деления на 2 справа.",
                "Повтори подсчёт единиц для новой строки, допиши ещё бит и переведи в 10-ю систему.",
            ],
        )
    if difficulty == 2:
        k = rng.randint(30, 120)
        n_ans = next(n for n in range(1, 200) if _auto_parity(n) > k)
        return _task(
            "inf-11", "inf", "ege", "5", 2,
            f"Алгоритм строит двоичную запись числа `N`, дважды дописывает справа бит чётности "
            f"(остаток от деления текущей суммы цифр на 2) и получает `R`. "
            f"Найдите **минимальное** `N`, при котором `R > {k}`.",
            str(n_ans),
            f"При `N = {n_ans - 1}` получаем `R = {_auto_parity(n_ans - 1)} ≤ {k}`, "
            f"при `N = {n_ans}` получаем `R = {_auto_parity(n_ans)} > {k}`. Ответ: `{n_ans}`.",
            [
                "Заметь, что дописывание двух бит справа умножает `N` на 4 и прибавляет от 0 до 3.",
                f"Начни проверку с `N ≈ {k} // 4`.",
                "Проверь в Python или вручную пару соседних `N` и выбери наименьшее с `R > K`.",
            ],
        )
    k = rng.randint(25, 110)
    n_ans = next(n for n in range(1, 200) if _auto_last2(n) > k)
    return _task(
        "inf-11", "inf", "ege", "5", 3,
        f"Алгоритм переводит `N` в двоичную запись `b`. Если `N` чётное, слева дописывается `10`, "
        f"иначе слева дописывается `1`, а справа `01`. Результат `R` переводится в десятичную систему. "
        f"Найдите **минимальное** `N`, для которого `R > {k}`.",
        str(n_ans),
        f"Перебором `N = 1, 2, ...` находим минимальное `N = {n_ans}` (даёт `R = {_auto_last2(n_ans)} > {k}`).",
        [
            "Раздели случаи для чётных и нечётных `N`.",
            "Помни, что добавление `10` слева увеличивает число на `2^(len(b)+1)`.",
            "В песочнице Python можно быстро проверить диапазон `for n in range(1, 50): ...`.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-8 (Расчёты по формулам, КИМ 12)
# ---------------------------------------------------------------------------

def _gen_oge_math8(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        # F = 1.8 * C + 32
        c_val = rng.choice([-25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, 35, 40])
        f_val = int(round(1.8 * c_val + 32))
        return _task(
            "oge-math-8", "math", "oge", "12", 1,
            f"Температура по шкале Фаренгейта вычисляется по формуле `t_F = 1.8·t_C + 32`. "
            f"Какой температуре по шкале Цельсия соответствует `{f_val}°F`?",
            str(c_val),
            f"`1.8·t_C = {f_val} − 32 = {f_val - 32}` ⇒ `t_C = {c_val}°C`.",
            [
                f"Подставь `t_F = {f_val}` в формулу.",
                "Перенеси `32` влево со знаком минус.",
                "Раздели результат на `1.8` (удобнее умножить на `10/18 = 5/9`).",
            ],
        )
    if difficulty == 2:
        # S = (a + b) / 2 * h, find b
        h = rng.choice([4, 6, 8, 10, 12])
        a = rng.randint(3, 12)
        b = rng.randint(a + 2, a + 16)
        s = ((a + b) * h) // 2
        return _task(
            "oge-math-8", "math", "oge", "12", 2,
            f"Площадь трапеции вычисляется по формуле `S = (a + b)·h / 2`. "
            f"Найдите основание `b`, если `S = {s}`, `a = {a}`, `h = {h}`.",
            str(b),
            f"`a + b = 2S / h = {2 * s} / {h} = {a + b}` ⇒ `b = {a + b} − {a} = {b}`.",
            [
                "Умножь обе части формулы на `2`, чтобы убрать знаменатель.",
                f"Раздели `2S = {2 * s}` на высоту `h = {h}`.",
                f"Вычти известное основание `a = {a}`.",
            ],
        )
    # difficulty 3: laser-cutter / 3D-print studio pricing P = a + b*(m - m0)
    a = rng.choice([120, 150, 180, 200])
    b = rng.choice([10, 12, 15, 20])
    t0 = rng.choice([5, 10])
    t = rng.randint(t0 + 4, t0 + 18)
    c_val = a + b * (t - t0)
    return _task(
        "oge-math-8", "math", "oge", "12", 3,
        f"В мастерской прототипирования аренда лазерного станка (в рублях) задаётся формулой `P = {a} + {b}·(m − {t0})` при `m > {t0}`, "
        f"где `m` — время работы в минутах. Определите стоимость `{t}`-минутного заказа.",
        str(c_val),
        f"`P = {a} + {b}·({t} − {t0}) = {a} + {b * (t - t0)} = {c_val}` руб.",
        [
            f"Сначала вычисли количество минут сверх базового пакета: `m − {t0}`.",
            f"Умножь дополнительное время на поминутную ставку `{b}` руб.",
            f"Прибавь фиксированную часть заказа `{a}` руб.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Математика: oge-math-9 (Фигуры на квадратной решётке, КИМ 18)
# ---------------------------------------------------------------------------

def _gen_oge_math9(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        base = rng.randint(4, 12)
        h = rng.randint(3, 9)
        area = Fraction(base * h, 2)
        return _task(
            "oge-math-9", "math", "oge", "18", 1,
            f"На клетчатой бумаге с размером клетки `1×1` изображён треугольник: "
            f"основание проходит ровно по `{base}` клеткам, а высота к нему равна `{h}` клеткам. "
            f"Найдите площадь треугольника.",
            _fmt_num(area),
            f"`S = (a · h) / 2 = ({base} · {h}) / 2 = {_fmt_num(area)}`.",
            [
                "Вспомни формулу площади треугольника через основание и высоту.",
                "Высота — перпендикуляр от вершины до прямой, содержащей основание.",
                f"Посчитай `({base} · {h}) / 2`.",
            ],
        )
    if difficulty == 2:
        a = rng.randint(2, 8)
        b = a + rng.randint(2, 8)
        h = rng.randint(3, 8)
        area = Fraction((a + b) * h, 2)
        return _task(
            "oge-math-9", "math", "oge", "18", 2,
            f"На клетчатой бумаге с клеткой `1×1` изображена трапеция с основаниями `{a}` и `{b}` клеток "
            f"и высотой `{h}` клеток. Найдите площадь трапеции.",
            _fmt_num(area),
            f"`S = (a + b) / 2 · h = ({a} + {b}) / 2 · {h} = {_fmt_num(area)}`.",
            [
                "Средняя линия трапеции равна полусумме оснований.",
                "Умножь среднюю линию на высоту.",
                f"Проверь: `({a + b} · {h}) / 2`.",
            ],
        )
    # difficulty 3: rhombus diagonals on grid (even product)
    d1 = rng.choice([4, 6, 8, 10, 12])
    d2 = rng.choice([4, 6, 8, 10])
    area = (d1 * d2) // 2
    return _task(
        "oge-math-9", "math", "oge", "18", 3,
        f"На клетчатой бумаге с размером клетки `1×1` изображён ромб. "
        f"Расстояния между противоположными вершинами (диагонали) равны `{d1}` и `{d2}` клеток. "
        f"Найдите площадь ромба.",
        str(area),
        f"`S = (d₁ · d₂) / 2 = ({d1} · {d2}) / 2 = {area}`.",
        [
            "Площадь ромба можно найти не через сторону, а через его диагонали.",
            "Диагонали ромба пересекаются под прямым углом.",
            f"Вычисли половину произведения диагоналей `({d1} · {d2}) / 2`.",
        ],
    )


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-8 (Декодирование сообщений, КИМ 2)
# ---------------------------------------------------------------------------

def _gen_oge_inf8(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        code_map = {"А": "01", "Б": "10", "В": "001", "Г": "110", "Д": "111"}
        word = "".join(rng.choices(list(code_map.keys()), k=rng.randint(3, 4)))
        encoded = "".join(code_map[ch] for ch in word)
        assert _count_decodings(encoded, code_map) == [word]
        table_str = ", ".join(f"`{k}: {v}`" for k, v in code_map.items())
        return _task(
            "oge-inf-8", "inf", "oge", "2", 1,
            f"Дана кодовая таблица: {table_str}. "
            f"Расшифруйте радиограмму `{encoded}` (в ответе запишите слово заглавными русскими буквами).",
            word,
            f"Код удовлетворяет условию Фано, поэтому разбиение единственно: "
            f"`{' '.join(code_map[c] for c in word)}` ⇒ `{word}`.",
            [
                "Двигайся по цепочке слева направо.",
                "Ни один код не является началом другого — значит первый совпавший код точно верный.",
                "Запиши буквы подряд без пробелов.",
            ],
        )
    if difficulty == 2:
        # Dynamically sample a uniquely decodable message over a non-prefix binary table
        base_codes = ["10", "101", "01", "110", "00"]
        letters = rng.choice([
            ["А", "Б", "В", "Г", "Д"],
            ["К", "Л", "М", "Н", "О"],
            ["П", "Р", "С", "Т", "У"],
        ])
        perm_codes = list(base_codes)
        rng.shuffle(perm_codes)
        bin_map = dict(zip(letters, perm_codes))
        word = ""
        encoded = ""
        for _ in range(40):
            cand = "".join(rng.choices(letters, k=rng.randint(3, 5)))
            enc = "".join(bin_map[c] for c in cand)
            if _count_decodings(enc, bin_map) == [cand]:
                word, encoded = cand, enc
                break
        if not word:
            word = letters[0] + letters[3] + letters[4]
            encoded = "".join(bin_map[c] for c in word)
        table_str = ", ".join(f"`{k}: {v}`" for k, v in bin_map.items())
        t_obj = _task(
            "oge-inf-8", "inf", "oge", "2", 2,
            f"Кодовая таблица: {table_str}. Расшифруйте однозначно декодируемую цепочку `{encoded}`.",
            word,
            f"Единственное разбиение: `{' | '.join(bin_map[c] for c in word)}` ⇒ `{word}`.",
            [
                "Отсеки тупиковые ветки: если после снятия кода нельзя продолжить — вернись назад.",
                "Иногда выгоднее проверять цепочку **справа налево**.",
                "Собери буквы в правильном порядке слева направо.",
            ],
        )
        t_obj["answer_type"] = "text"
        return t_obj
    # difficulty 3: uniquely decodable message with overlapping prefixes
    base_codes_3 = ["01", "010", "11", "100", "101"]
    letters_3 = rng.choice([
        ["А", "Б", "В", "Г", "Д"],
        ["З", "И", "К", "Л", "М"],
        ["С", "Т", "У", "Ф", "Х"],
    ])
    perm_3 = list(base_codes_3)
    rng.shuffle(perm_3)
    uniq_map = dict(zip(letters_3, perm_3))
    word = ""
    encoded = ""
    for _ in range(50):
        cand = "".join(rng.choices(letters_3, k=rng.randint(3, 5)))
        enc = "".join(uniq_map[c] for c in cand)
        if _count_decodings(enc, uniq_map) == [cand]:
            word, encoded = cand, enc
            break
    if not word:
        word = letters_3[2] + letters_3[3] + letters_3[4]
        encoded = "".join(uniq_map[c] for c in word)
    table_str = ", ".join(f"`{k}: {v}`" for k, v in uniq_map.items())
    t_obj = _task(
        "oge-inf-8", "inf", "oge", "2", 3,
        f"Используется неравномерный код: {table_str}. "
        f"Цепочка `{encoded}` расшифровывается единственным образом. "
        f"Запишите получившееся слово (заглавными русскими буквами без пробелов).",
        word,
        f"Единственный путь разбиения: `{' | '.join(uniq_map[c] for c in word)}` ⇒ `{word}`.",
        [
            "Попробуй начать с самого длинного подходящего кода и проверь остаток.",
            "Если начало совпадает и с `01`, и с `010`, разбери обе ветки до конца.",
            "Оставь только ту ветку, где вся строка разобралась без остатка.",
        ],
    )
    t_obj["answer_type"] = "text"
    return t_obj


# ---------------------------------------------------------------------------
# ОГЭ Информатика: oge-inf-9 (Файловые маски и каталоги, КИМ 11, 12)
# ---------------------------------------------------------------------------

def _gen_oge_inf9(difficulty: int, rng: random.Random) -> dict[str, Any]:
    if difficulty == 1:
        exts = [("doc", "отчёт"), ("txt", "текст"), ("pdf", "справка"), ("png", "схема")]
        target_ext, label = rng.choice(exts)
        n_match = rng.randint(3, 7)
        n_other = rng.randint(4, 9)
        return _task(
            "oge-inf-9", "inf", "oge", "12", 1,
            f"В каталоге хранится `{n_match}` файлов с расширением `.{target_ext}` ({label}) и "
            f"`{n_other}` файлов с другими расширениями (например, `.bak`, `.{target_ext}x`). "
            f"Сколько файлов найдёт маска `*.{target_ext}`?",
            str(n_match),
            f"Маска `*.{target_ext}` допускает любое имя до точки и **точное** совпадение расширения `.{target_ext}`. "
            f"Подходит `{n_match}` файлов (`.{target_ext}x` не подходит!).",
            [
                "Символ `*` заменяет любую последовательность символов (включая пустую).",
                f"После точки должно быть ровно `{target_ext}`, без лишних букв.",
                "Посчитай только файлы с точным расширением.",
            ],
        )
    if difficulty == 2:
        # Exact path depth after operations: up, up, down into folder
        root = rng.choice(["D:\\", "C:\\"])
        f1 = rng.choice(["Docs", "Files", "Study", "Data"])
        f2 = rng.choice(["2026", "EGE", "OGE", "Math"])
        f3 = rng.choice(["Tests", "Tasks", "Drafts"])
        f_new = rng.choice(["Archive", "Export", "Results"])
        up = rng.choice([1, 2])
        if up == 1:
            ans = f"{root}{f1}\\{f2}\\{f_new}"
            desc = "один уровень вверх, а затем вошли в каталог"
        else:
            ans = f"{root}{f1}\\{f_new}"
            desc = "два уровня вверх, а затем вошли в каталог"
        return _task(
            "oge-inf-9", "inf", "oge", "11", 2,
            f"Пользователь находился в каталоге `{root}{f1}\\{f2}\\{f3}`. "
            f"Затем он поднялся на {desc} `{f_new}`. "
            f"Запишите полный путь к текущему каталогу.",
            ans,
            f"Каждый подъём на уровень вверх отбрасывает последнюю папку. "
            f"После входа в `{f_new}` получаем `{ans}`.",
            [
                "Один шаг вверх удаляет одну самую правую папку из пути.",
                f"Выполни {up} шаг(а) вверх от `{f3}`.",
                f"Добавь `\\{f_new}` в конец оставшегося пути.",
            ],
        )
    # difficulty 3: matching ? mask length rule
    exact_names = ["a1b", "c2d", "x9y", "m4k", "z7p", "q0w"]
    extra_names = ["ab", "a12b", "c3de", "xy", "k88m"]
    k = rng.randint(3, len(exact_names))
    chosen_ok = exact_names[:k]
    chosen_bad = extra_names[: rng.randint(2, len(extra_names))]
    names = chosen_ok + chosen_bad
    rng.shuffle(names)
    ext = rng.choice(["txt", "dat", "csv"])
    files_list = ", ".join(f"`{nm}.{ext}`" for nm in names)
    return _task(
        "oge-inf-9", "inf", "oge", "12", 3,
        f"В папке лежат файлы: {files_list}. "
        f"Сколько файлов подходит под маску `???.{ext}`?",
        str(k),
        f"Знак `?` заменяет **ровно один** символ, значит имя до точки должно иметь длину ровно `3`: "
        f"{', '.join(f'`{nm}.{ext}`' for nm in chosen_ok)} — всего `{k}`.",
        [
            "Не путай `?` и `*`: `?` всегда означает ровно один любой символ.",
            "Посчитай длину имени каждого файла **до точки**.",
            "Выбери файлы длиной ровно 3 символа.",
        ],
    )


KIM40_GENERATORS: dict[str, Callable[[int, random.Random], dict[str, Any]]] = {
    "math-10": _gen_math10,
    "math-11": _gen_math11,
    "inf-10": _gen_inf10,
    "inf-11": _gen_inf11,
    "oge-math-8": _gen_oge_math8,
    "oge-math-9": _gen_oge_math9,
    "oge-inf-8": _gen_oge_inf8,
    "oge-inf-9": _gen_oge_inf9,
}
