from __future__ import annotations

import re
from typing import Any

from app.tts_service import normalize_speech_text

_RU_VOWELS = set("аеёиоуыэюяАЕЁИОУЫЭЮЯ")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")
_CLAUSE_SPLIT_RE = re.compile(r"(?<=[,:;—–])\s+")
_TOKEN_SPAN_RE = re.compile(r"\d+(?:[.,]\d+)?|[A-Za-zА-Яа-яЁё0-9_]+|[.!?…]+|[,;:—–]+|\S+")
_NUM_WORDS_0_19 = (
    "ноль", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять",
    "десять", "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать",
    "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать",
)
_NUM_TENS = (
    "", "", "двадцать", "тридцать", "сорок", "пятьдесят",
    "шестьдесят", "семьдесят", "восемьдесят", "девяносто",
)
_NUM_HUNDREDS = (
    "", "сто", "двести", "триста", "четыреста", "пятьсот",
    "шестьсот", "семьсот", "восемьсот", "девятьсот",
)

# Stems for matching digits inside board formulas against spoken Russian prose
_DIGIT_STEMS: dict[str, tuple[str, ...]] = {
    "0": ("ноль", "нул", "нулю", "нуля", "нулем", "нулём"),
    "1": ("один", "одн", "единиц", "перв"),
    "2": ("два", "две", "двух", "двум", "двойк", "втор"),
    "3": ("три", "трёх", "трех", "трём", "трем", "тройк", "трет"),
    "4": ("четыр", "четв"),
    "5": ("пять", "пяти", "пятёрк", "пятерк", "пят"),
    "6": ("шесть", "шести", "шест"),
    "7": ("семь", "семи", "семёрк", "семерк"),
    "8": ("восемь", "восьми", "восьм"),
    "9": ("девять", "девяти", "девят"),
    "10": ("десять", "десяти", "десят"),
    "11": ("одиннадцат",),
    "12": ("двенадцат",),
    "15": ("пятнадцат",),
    "16": ("шестнадцат",),
    "20": ("двадцат",),
    "24": ("двадцать четыр", "двадцати четыр"),
    "25": ("двадцать пят", "двадцати пят"),
    "36": ("тридцать шест",),
    "49": ("сорок девят",),
    "100": ("сто", "ста", "сот"),
}

_PY_TOKEN_SYNS: dict[str, tuple[str, ...]] = {
    "for": ("слово for", "цикл for", "for ", "for,", "for("),
    "while": ("цикл while", "пока внутри", "while ", "while,"),
    "in": ("слово in", " in ", "перебор", "внутри"),
    "range": ("функция range", "range(", "range ", "range", "диапазон"),
    "print": ("команда print", "print(", "print ", "вывед", "вывод", "напечата"),
    "if": ("условие if", " if ", "if(", "если "),
    "elif": ("elif", "иначе если"),
    "else": ("ветка else", "else:", "else", "иначе"),
    "def": ("функци", "def "),
    "return": ("return", "возвращ", "верн"),
    "break": ("break", "прерв", "остановит"),
    "continue": ("continue", "пропуст"),
    ":": ("двоеточи",),
    "__indent__": ("четыре пробела", "пробел", "отступ", "тело цикла", "телом цикла", "внутри цикла"),
    "//": ("двойной слеш", "целочисленн", "целую часть", "целая часть"),
    "%": ("процент", "остаток", "остатк"),
    "==": ("двойное равно", "равно "),
    "!=": ("не равно", "!="),
    "+=": ("прибавля", "увеличива", "складыва", "+="),
    "-=": ("вычита", "уменьша", "-="),
    "and": (" and ", "и одновременно"),
    "or": (" or ", "или хотя бы"),
    "not": (" not ", "отрицани"),
    "len": ("len(", "длин"),
    "sum": ("sum(", "сумм"),
    "min": ("min(", "миним"),
    "max": ("max(", "максим"),
    "int": ("int(", "целое число"),
    "bin": ("bin(", "двоичн"),
    "set": ("set(", "множеств"),
    "abs": ("abs(", "модул"),
    "replace": ("replace", "замен"),
    "split": ("split", "разоб"),
    "count": ("count", "подсчит", "считает"),
}

_MATH_TERM_SYNS: dict[str, tuple[str, ...]] = {
    "ax²": ("а икс в квадрате", "ax²", "старший коэффициент", "общий вид"),
    "bx": ("бэ икс", "bx", "обычным иксом", "второе слагаемое"),
    "c": ("цэ", "свободное число", "свободный член"),
    "d": ("дискриминант", "d =", "d=", "формула"),
    "√d": ("корень из дискриминанта", "корень из д", "√d", "извлекли корень"),
    "sin": ("синус", "sin"),
    "cos": ("косинус", "cos"),
    "tg": ("тангенс", "tg"),
    "ctg": ("котангенс", "ctg"),
    "log": ("логарифм", "log"),
    "π": ("пи", "π"),
    "α": ("альфа", "α"),
    "≠": ("не равен", "не равно", "≠"),
    "≤": ("меньше или равно", "меньше либо равно", "≤"),
    "≥": ("больше или равно", "больше либо равно", "≥"),
    ">": ("больше", ">"),
    "<": ("меньше", "<"),
    "±": ("плюс минус", "±"),
    "²": ("в квадрате", "квадрат"),
    "³": ("в кубе", "куб"),
    "√": ("корень из", "корень", "√"),
    "⇒": ("следовательно", "отсюда", "получим", "получаем", "значит"),
    "ответ": ("итоговый ответ", "ответ:", "ответ ", "ответ"),
}

_PY_KEYWORDS = frozenset({
    "from", "import", "def", "return", "for", "while", "if", "elif", "else",
    "in", "and", "or", "not", "pass", "break", "continue", "True", "False", "None",
})
_PY_BUILTINS = frozenset({
    "range", "print", "len", "sum", "min", "max", "any", "all", "lru_cache",
    "int", "bin", "hex", "float", "str", "list", "set", "dict", "replace", "count",
    "abs", "split", "oct", "ceil", "sorted", "enumerate",
})
_CODE_TOK_RE = re.compile(
    r"('(?:\\.|[^'])*'|\"(?:\\.|[^\"])*\"|//|==|!=|<=|>=|\+=|-=|\*=|/=|->|⇒|→"
    r"|[A-Za-zА-Яа-яЁё_][A-Za-zА-Яа-яЁё0-9_]*|\d+(?:[.,]\d+)?|[()[\]{}:.,+\-*/%<>=]|\s+|.)"
)


def _int_to_ru_words(n: int) -> str:
    n = abs(int(n))
    if n < 20:
        return _NUM_WORDS_0_19[n]
    if n < 100:
        t, u = divmod(n, 10)
        return _NUM_TENS[t] + (f" {_NUM_WORDS_0_19[u]}" if u else "")
    if n < 1000:
        h, rem = divmod(n, 100)
        return _NUM_HUNDREDS[h] + (f" {_int_to_ru_words(rem)}" if rem else "")
    if n < 1_000_000:
        th, rem = divmod(n, 1000)
        th_w = "одна тысяча" if th == 1 else "две тысячи" if th == 2 else f"{_int_to_ru_words(th)} тысяч"
        return th_w + (f" {_int_to_ru_words(rem)}" if rem else "")
    return " ".join(_NUM_WORDS_0_19[int(d)] for d in str(n))


def _estimate_syllable_weight(token: str, mascot: str) -> float:
    if not token:
        return 0.0
    if re.fullmatch(r"[.!?…]+", token):
        return 4.4
    if re.fullmatch(r"[,;:—–]+", token):
        return 2.2
    if re.fullmatch(r"\d+(?:[.,]\d+)?", token):
        parts = re.split(r"[.,]", token)
        spoken = _int_to_ru_words(int(parts[0])) if parts[0].isdigit() else token
        if len(parts) > 1 and parts[1].isdigit():
            spoken += " целых " + _int_to_ru_words(int(parts[1])) + " десятых"
        v = sum(1 for ch in spoken if ch in _RU_VOWELS)
        return max(1.1, v + 0.14 * max(0, len(spoken) - v))
    norm = normalize_speech_text(token, mascot=mascot)
    ns = re.sub(r"\+(?=[аеёиоуыэюяАЕЁИОУЫЭЮЯ])", "", norm)
    if not ns:
        return 0.25
    vowels = sum(1 for ch in ns if ch in _RU_VOWELS)
    alpha = sum(1 for ch in ns if ch.isalpha())
    if vowels > 0:
        return vowels + 0.16 * max(0, alpha - vowels)
    return max(0.35, 0.22 * len(ns))


def build_spoken_timeline(speech: str, mascot: str = "pifagor") -> tuple[str, list[float], float]:
    s = str(speech or "")
    n = len(s)
    cum = [0.0] * (n + 1)
    if not n:
        return s, cum, 1.0
    pos = 0
    for m in _TOKEN_SPAN_RE.finditer(s):
        st, en = m.start(), m.end()
        while pos < st:
            cum[pos + 1] = cum[pos]
            pos += 1
        w = _estimate_syllable_weight(m.group(0), mascot)
        span_len = max(1, en - st)
        step = w / span_len
        for k in range(st, en):
            cum[k + 1] = cum[k] + step
        pos = en
    while pos < n:
        cum[pos + 1] = cum[pos]
        pos += 1
    total = max(1.0, cum[n])
    return s, cum, total


def _char_to_pct(char_idx: int, cum: list[float], total: float) -> float:
    safe = max(0, min(len(cum) - 1, int(char_idx)))
    return round((cum[safe] / total) * 100.0, 1)


def _split_long_cue(sentence: str, max_len: int = 88) -> list[str]:
    trimmed = sentence.strip()
    if not trimmed:
        return []
    if len(trimmed) <= max_len:
        return [trimmed]
    clauses = [p.strip() for p in _CLAUSE_SPLIT_RE.split(trimmed) if p.strip()]
    out: list[str] = []
    cur = ""
    for cl in clauses:
        if len(cl) > max_len:
            if cur:
                out.append(cur)
                cur = ""
            buf = ""
            for w in cl.split():
                if not buf:
                    buf = w
                elif len(buf) + 1 + len(w) <= max_len:
                    buf = f"{buf} {w}"
                else:
                    out.append(buf)
                    buf = w
            if buf:
                out.append(buf)
        elif not cur:
            cur = cl
        elif len(cur) + 1 + len(cl) <= max_len:
            cur = f"{cur} {cl}"
        else:
            out.append(cur)
            cur = cl
    if cur:
        out.append(cur)
    return out


def _build_subtitle_cues(speech: str, cum: list[float], total: float) -> list[dict[str, Any]]:
    clean = re.sub(r"<[^>]+>", " ", speech or "")
    clean = re.sub(r"\s+", " ", clean).strip()
    if not clean:
        return []
    sentences = [s.strip() for s in _SENT_SPLIT_RE.split(clean) if s.strip()]
    pieces: list[str] = []
    for sent in sentences:
        if len(sent) <= 96:
            pieces.append(sent)
        else:
            pieces.extend(_split_long_cue(sent, 88))
    cues: list[dict[str, Any]] = []
    cursor = 0
    for i, piece in enumerate(pieces):
        pos = speech.find(piece, cursor)
        if pos < 0:
            pos = speech.find(piece[: min(16, len(piece))], max(0, cursor - 10))
        if pos < 0:
            pos = cursor
        end_pos = min(len(speech), pos + len(piece))
        start_pct = 0.0 if i == 0 else _char_to_pct(pos, cum, total)
        end_pct = 100.0 if i == len(pieces) - 1 else _char_to_pct(end_pos, cum, total)
        if cues and start_pct < cues[-1]["start_pct"]:
            start_pct = cues[-1]["start_pct"]
        if end_pct < start_pct + 0.5 and i < len(pieces) - 1:
            end_pct = min(99.5, start_pct + 0.5)
        cues.append({"text": piece, "start_pct": round(start_pct, 1), "end_pct": round(end_pct, 1)})
        cursor = max(cursor, end_pos)
    return cues


def _tokenize_inf_trackable(line: str) -> list[tuple[str, str]]:
    """Return list of (key, display_text) matching frontend _tokenizeCodeLine."""
    raw = str(line or "")
    out: list[tuple[str, str]] = []
    im = re.match(r"^( +)", raw)
    rest = raw
    if im and len(im.group(1)) >= 2:
        out.append(("__indent__", "__indent__"))
        rest = raw[len(im.group(1)):]
    elif im:
        rest = raw[len(im.group(1)):]
    # strip comment respecting quotes
    in_q: str | None = None
    c_idx = -1
    for i, ch in enumerate(rest):
        if in_q:
            if ch == in_q and (i == 0 or rest[i - 1] != "\\"):
                in_q = None
        elif ch in ("'", '"'):
            in_q = ch
        elif ch == "#":
            c_idx = i
            break
    code_part = rest[:c_idx] if c_idx >= 0 else rest
    for m in _CODE_TOK_RE.finditer(code_part):
        piece = m.group(0)
        if piece.isspace():
            continue
        if piece[0] in ("'", '"'):
            out.append((piece.lower(), piece))
        elif piece in _PY_KEYWORDS or piece in _PY_BUILTINS:
            out.append((piece.lower(), piece))
        elif re.fullmatch(r"(?://|==|!=|<=|>=|\+=|-=|\*=|/=|->|⇒|→|[+\-*/%<>=:])", piece):
            out.append((piece, piece))
        elif piece[0].isdigit():
            out.append((piece, piece))
        elif re.fullmatch(r"[()[\]{}.,]", piece):
            continue
        else:
            out.append((piece.lower(), piece))
    return out


def _clean_math_line(line: str) -> str:
    s = str(line or "").strip()
    s = s.replace("$", "")
    s = re.sub(r"\\d?frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r" \1/\2 ", s)
    s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r" √(\1) ", s)
    s = re.sub(r"\\text\s*\{([^{}]+)\}", r" \1 ", s)
    s = s.replace("\\cdot", "·").replace("\\times", "×").replace("\\neq", "≠")
    s = s.replace("\\le", "≤").replace("\\leq", "≤").replace("\\ge", "≥").replace("\\geq", "≥")
    s = s.replace("\\pm", "±").replace("\\Rightarrow", "⇒").replace("\\to", "→")
    s = s.replace("\\pi", "π").replace("\\alpha", "α").replace("\\beta", "β")
    s = re.sub(r"\\([a-zA-Z]+)", r" \1 ", s)
    s = s.replace("{,}", ",").replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", s).strip()


def _phrase_candidates_for_math_line(line: str) -> list[str]:
    clean = _clean_math_line(line)
    low = clean.lower()
    phrases: list[str] = []
    # Full recognizable Russian patterns first (highest precision!)
    if "ax²" in low and "bx" in low and "c" in low:
        phrases.extend(["общий вид такого уравнения", "общий вид", "а икс в квадрате плюс бэ икс"])
    if re.search(r"2x²\s*[−-]\s*7x\s*\+\s*3", low):
        phrases.extend(["два икс в квадрате минус семь икс плюс три", "два икс в квадрате"])
    if re.search(r"a\s*=\s*2", low) and re.search(r"b\s*=\s*[−-]7", low):
        phrases.extend(["а равно двум", "а равно 2"])
    if re.search(r"d\s*=\s*b²", low):
        phrases.extend(["дискриминант равен бэ в квадрате", "дискриминант равен"])
    elif re.search(r"\bd\s*=", low) and not re.search(r"\bd\s*=\s*0\b", low):
        phrases.extend(["считаем дискриминант", "дискриминант равен", "дискриминант", "минус семь в квадрате"])
    if re.search(r"d\s*>\s*0", low):
        phrases.extend(["случай первый: дискриминант строго больше нуля", "дискриминант строго больше нуля", "дискриминант больше нуля"])
    if re.search(r"d\s*=\s*0", low):
        phrases.extend(["случай второй: дискриминант равен нулю", "дискриминант равен нулю"])
    if re.search(r"d\s*<\s*0", low):
        phrases.extend(["случай третий: дискриминант меньше нуля", "дискриминант меньше нуля"])
    if re.search(r"x₁\s*=", low) or re.search(r"x_1\s*=", low):
        phrases.extend(["первый корень", "икс первый", "икс один"])
    if re.search(r"x₂\s*=", low) or re.search(r"x_2\s*=", low):
        phrases.extend(["второй корень", "икс второй", "икс два"])
    if re.match(r"^(?:[#\s]*)ответ\s*:", low):
        phrases.extend(["итоговый ответ", "ответ:"])

    # Generic symbolic/Russian number+variable cues (skip bare single digits to prevent false hits!)
    for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*([a-zа-яё])²", low):
        num, var = m.group(1), m.group(2)
        ru_var = {"x": "икс", "y": "игрек", "a": "а", "b": "бэ", "c": "цэ"}.get(var, var)
        for st in _DIGIT_STEMS.get(num, (num,)):
            phrases.append(f"{st} {ru_var} в квадрате")
        phrases.append(f"{num}{var}")
    for m in re.finditer(r"(\d+(?:[.,]\d+)?)", low):
        num = m.group(1)
        if len(num) >= 2:
            phrases.append(num)
            for st in _DIGIT_STEMS.get(num, ()):
                phrases.append(st)
    for word in re.findall(r"[а-яё]{4,}", low):
        if word not in {"если", "когда", "либо", "тогда", "здесь", "быть", "может", "всегда", "через"}:
            phrases.append(word)
    for kw, syns in _MATH_TERM_SYNS.items():
        if kw in low:
            phrases.extend(syns)
    # Deduplicate preserving order
    seen: set[str] = set()
    uniq: list[str] = []
    for p in phrases:
        pl = p.lower().strip()
        if len(pl) >= 2 and pl not in seen:
            seen.add(pl)
            uniq.append(pl)
    return uniq


def _find_first_hit(speech_lower: str, phrases: list[str], start_pos: int, end_pos: int) -> int:
    end_pos = min(len(speech_lower), max(start_pos, end_pos))
    for p in phrases:
        pl = p.lower().strip()
        if len(pl) < 2:
            continue
        pos = speech_lower.find(pl, start_pos, end_pos)
        if pos >= 0:
            return pos
    return -1


def _find_inf_line_start(line: str, speech_lower: str, start_pos: int, end_pos: int) -> int:
    raw = line.strip()
    if raw.lower().startswith("# ответ"):
        return _find_first_hit(speech_lower, ["итоговый ответ", "ответ:"], start_pos, end_pos)
    if raw.startswith("# ---"):
        return _find_first_hit(speech_lower, ["выполняем по шагам", "идея решения", "решени"], start_pos, end_pos)
    tokens = _tokenize_inf_trackable(line)
    # Try exact high-signal phrases first
    phrases: list[str] = []
    for key, _disp in tokens[:5]:
        if key == "__indent__":
            continue
        if key in _PY_TOKEN_SYNS:
            phrases.extend(_PY_TOKEN_SYNS[key])
        elif key in _DIGIT_STEMS:
            phrases.extend(_DIGIT_STEMS[key])
            phrases.append(key)
        elif len(key) >= 2:
            phrases.append(key)
    hit = _find_first_hit(speech_lower, phrases, start_pos, end_pos)
    if hit >= 0:
        return hit
    # Check comment text in Russian
    if "#" in line:
        comment = line.split("#", 1)[1].lower()
        ru_words = [w for w in re.findall(r"[а-яё]{4,}", comment)]
        hit = _find_first_hit(speech_lower, ru_words, start_pos, end_pos)
        if hit >= 0:
            return hit
    return -1


def _find_inf_token_cues(
    lines: list[str],
    line_cues: list[float],
    intro_end_pct: float,
    speech_lower: str,
    cum: list[float],
    total: float,
) -> list[dict[str, Any]]:
    token_cues: list[dict[str, Any]] = []
    # Map percent back to approx char position for windowing
    n_chars = max(1, len(speech_lower))

    def pct_to_char(pct: float) -> int:
        target = (pct / 100.0) * total
        lo, hi = 0, n_chars
        while lo < hi:
            mid = (lo + hi) // 2
            if cum[mid] < target:
                lo = mid + 1
            else:
                hi = mid
        return lo

    for li, line in enumerate(lines):
        tokens = _tokenize_inf_trackable(line)
        if not tokens:
            continue
        start_pct = max(intro_end_pct, float(line_cues[li])) if li == 0 else float(line_cues[li])
        end_pct = float(line_cues[li + 1]) if li + 1 < len(line_cues) else 98.0
        end_pct = max(start_pct + 2.0, end_pct)
        cursor_char = pct_to_char(start_pct)
        limit_char = pct_to_char(min(99.5, end_pct + 2.0))

        anchored: list[float | None] = [None] * len(tokens)
        for ti, (key, _disp) in enumerate(tokens):
            syns: list[str] = []
            if key in _PY_TOKEN_SYNS:
                syns.extend(_PY_TOKEN_SYNS[key])
            elif key in _DIGIT_STEMS:
                syns.extend(_DIGIT_STEMS[key])
                syns.append(key)
            elif len(key) == 1 and key.isalpha():
                syns.extend(["имя переменной", "переменн", "счётчик", "счетчик", f" {key} ", f" {key},", f"({key})"])
            elif len(key) >= 2:
                syns.append(key)
            hit = _find_first_hit(speech_lower, syns, cursor_char, limit_char)
            if hit >= 0:
                cand_pct = _char_to_pct(hit, cum, total)
                if start_pct - 1.5 <= cand_pct <= end_pct + 1.5:
                    anchored[ti] = max(start_pct, min(end_pct - 0.3, cand_pct))
                    cursor_char = hit + 1

        # Smooth monotonic fill for unanchored tokens
        last_p = start_pct
        m = len(tokens)
        for ti in range(m):
            val = anchored[ti]
            if val is None:
                next_idx = -1
                for j in range(ti + 1, m):
                    if anchored[j] is not None:
                        next_idx = j
                        break
                if next_idx >= 0:
                    next_p = max(last_p + 0.4, float(anchored[next_idx]))
                    val = last_p if ti == 0 else last_p + (next_p - last_p) / (next_idx - ti + 1)
                else:
                    rem_end = start_pct + max(2.0, (end_pct - start_pct) * 0.90)
                    val = last_p if ti == 0 else last_p + (rem_end - last_p) / (m - ti + 1)
            val = round(max(last_p, min(99.0, float(val))), 1)
            last_p = val
            token_cues.append({"line": li, "token": tokens[ti][1], "pct": val})
    return token_cues


def _compute_segment_sync(seg: dict[str, Any], mascot: str) -> None:
    speech = str(seg.get("speech") or seg.get("text") or "").strip()
    if not speech:
        return
    is_inf = mascot == "bayt" or seg.get("kind") == "inf"
    _, cum, total = build_spoken_timeline(speech, mascot=mascot)
    speech_lower = speech.lower()
    n_chars = len(speech_lower)

    # Subtitle cues locked to spoken-syllable timeline
    seg["subtitle_cues"] = _build_subtitle_cues(speech, cum, total)

    raw_board = str(seg.get("formula_or_code") or seg.get("formula") or seg.get("code") or "").strip()
    lines = [ln.rstrip() for ln in raw_board.splitlines() if ln.strip()][:10]
    if not lines:
        return

    # 1. Detect where Line 0 is FIRST mentioned in speech (intro gate!)
    # If the lecturer spends the first 15-45% giving motivation before naming Line 0,
    # intro_end_pct holds back token spotlighting until Line 0 is actually spoken.
    if is_inf:
        l0_hit = _find_inf_line_start(lines[0], speech_lower, 0, int(n_chars * 0.72))
    else:
        l0_phrases = _phrase_candidates_for_math_line(lines[0])
        l0_hit = _find_first_hit(speech_lower, l0_phrases, 0, int(n_chars * 0.75))

    intro_end_pct = 0.0
    if l0_hit > 0:
        cand = _char_to_pct(l0_hit, cum, total)
        # Only activate intro gate if the formula genuinely starts after an introductory sentence (>= 10%)
        if cand >= 10.0 and cand <= 62.0:
            intro_end_pct = round(cand, 1)
    seg["intro_end_pct"] = intro_end_pct

    # 2. Compute accurate monotonic line_cues
    n_lines = len(lines)
    raw_cues: list[float] = [0.0]
    cursor = max(0, l0_hit) if l0_hit > 0 and intro_end_pct >= 10.0 else 0
    if n_lines > 1:
        hits: list[int | None] = [cursor]
        for li in range(1, n_lines):
            # Don't let line i jump ahead of realistic end
            win_start = min(n_chars - 1, cursor + max(8, int(n_chars * 0.03)))
            if is_inf:
                h = _find_inf_line_start(lines[li], speech_lower, win_start, n_chars)
            else:
                ph = _phrase_candidates_for_math_line(lines[li])
                h = _find_first_hit(speech_lower, ph, win_start, n_chars)
            if h >= 0:
                hits.append(h)
                cursor = h
            else:
                hits.append(None)

        # Convert anchored hits to pct, interpolate missing ones smoothly
        hit_pcts: list[float | None] = [0.0] + [
            _char_to_pct(h, cum, total) if h is not None else None for h in hits[1:]
        ]
        prev = max(intro_end_pct, 0.0)
        for li in range(1, n_lines):
            val = hit_pcts[li]
            if val is None:
                # Find next anchor
                next_i = -1
                for j in range(li + 1, n_lines):
                    if hit_pcts[j] is not None:
                        next_i = j
                        break
                next_p = float(hit_pcts[next_i]) if next_i >= 0 else 94.0
                steps = (next_i - li + 1) if next_i >= 0 else (n_lines - li + 1)
                val = prev + max(2.0, (max(prev + 2.0, next_p) - prev) / steps)
            val = round(max(prev + 1.5, min(97.0, float(val))), 1)
            prev = val
            raw_cues.append(val)

    seg["line_cues"] = raw_cues

    # 3. For Informatics, precompute exact token_cues when none manually curated
    if is_inf:
        if not seg.get("token_cues"):
            tc = _find_inf_token_cues(lines, raw_cues, intro_end_pct, speech_lower, cum, total)
            if tc:
                seg["token_cues"] = tc


def enrich_lectures_sync(lectures: dict[str, dict[str, Any]]) -> None:
    """Populate spoken-syllable subtitle_cues, intro_end_pct, line_cues, and token_cues for all 52 lectures."""
    for _lid, lec in lectures.items():
        mascot = str(lec.get("mascot") or "pifagor")
        for seg in lec.get("segments") or []:
            if isinstance(seg, dict):
                _compute_segment_sync(seg, mascot)
