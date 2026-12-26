from __future__ import annotations

import base64
import hashlib
import json
import logging
import re
from pathlib import Path

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

YANDEX_TTS_V3_URL = "https://tts.api.cloud.yandex.net/tts/v3/utteranceSynthesis"

VOICE_STYLE_PRESETS: dict[str, tuple[str | None, float]] = {
    "denis": ("casual", 1.06),
    "vasily": ("support", 1.06),
}

_TAG_RE = re.compile(r"<[^>]+>")
_MD_RE = re.compile(r"(\*\*|__|\*|`|~~)")
_WS_RE = re.compile(r"\s+")

_LATEX_DFRAC_RE = re.compile(r"\\d?frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}")
_LATEX_SQRT_RE = re.compile(r"\\sqrt\s*\{([^{}]+)\}")
_LATEX_TEXT_RE = re.compile(r"\\text\s*\{([^{}]+)\}")
_PY_POW_RE = re.compile(r"(?<=[\w)])\s*\*\*\s*(?=[\w(])")
_MODULUS_RE = re.compile(r"(?<!\s)\|([^|\n]{1,28})\|(?!\s)")
_MODULUS_WS_RE = re.compile(r"\|([^|\n]{1,28})\|")
_POW_PAREN_RE = re.compile(r"\^\(([^)]+)\)")
_POW_SIMPLE_RE = re.compile(r"\^([A-Za-z0-9]+)")
_SLICE_2_RE = re.compile(r"\[\s*2\s*:\s*\]")
_SLICE_GEN_RE = re.compile(r"\[\s*([^:\]]*)\s*:\s*([^\]]*)\s*\]")
_PCT_ADJ_RE = re.compile(r"(\d+)\s*%-н")
_PCT_NUM_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
_WORD_SLASH_RE = re.compile(r"\b([A-Za-zА-Яа-яЁё]{2,})\s*/\s*([A-Za-zА-Яа-яЁё]{2,})\b")
_CELL_REF_RE = re.compile(r"\b([A-Ca-c])(\d{1,2})\b")

_MATH_REPLACEMENTS = (
    ("≠", " не равно "),
    ("≤", " меньше или равно "),
    ("≥", " больше или равно "),
    ("⇒", " следовательно "),
    ("→", " следовательно "),
    ("⇔", " тогда и только тогда "),
    ("±", " плюс минус "),
    ("²", " в квадрате "),
    ("³", " в кубе "),
    ("⁴", " в четвёртой степени "),
    ("√", " корень из "),
    ("π", " пи "),
    ("α", " альфа "),
    ("β", " бета "),
    ("γ", " гамма "),
    ("Δ", " дельта "),
    ("∈", " принадлежит "),
    ("∞", " бесконечность "),
    ("∪", " объединение "),
    ("∩", " пересечение "),
    ("⊥", " перпендикулярно "),
    ("△", " треугольник "),
    ("∠", " угол "),
    ("∑", " сумма "),
    ("÷", " разделить на "),
    ("½", " одна вторая "),
    ("₀", " ноль "),
    ("₁", " один "),
    ("₂", " два "),
    ("₃", " три "),
    ("₄", " четыре "),
    ("ₙ", " эн "),
    ("ᵢ", " и "),
    ("¬", " не "),
    ("≡", " эквивалентно "),
    ("∧", " и "),
    ("∨", " или "),
    ("·", " умножить на "),
    ("×", " умножить на "),
    ("−", " минус "),
)

_MATH_COMBOS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])f\s*\(\s*x\s*\)", re.IGNORECASE), "эф от икс"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])g\s*\(\s*x\s*\)", re.IGNORECASE), "жэ от икс"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])f\s*\(\s*(\d+)\s*\)", re.IGNORECASE), r"эф от \1"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])kx(?![A-Za-zА-Яа-яЁё])", re.IGNORECASE), "ка икс"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])at(?![A-Za-zА-Яа-яЁё])"), "а тэ"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])ax(?=\s|²|в\s+квадрате|$|[+\-=,;.)])", re.IGNORECASE), "а икс"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])bx(?=\s|$|[+\-=,;.)])", re.IGNORECASE), "бэ икс"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])4ac(?![A-Za-zА-Яа-яЁё])", re.IGNORECASE), "четыре а цэ"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])2a(?![A-Za-zА-Яа-яЁё])", re.IGNORECASE), "два а"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])x₁,₂"), "икс один и два"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])x₁"), "икс один"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])x₂"), "икс два"),
    (re.compile(r"(?<![A-Za-zА-Яа-яЁё])x\s*([12])(?![A-Za-z0-9])", re.IGNORECASE), r"икс \1"),
]

_MATH_LETTERS: dict[str, str] = {
    "D": "дискримин+ант",
    "S": "эс",
    "V": "вэ",
    "P": "пэ",
    "R": "эр",
    "C": "цэ",
    "Q": "ку",
    "I": "и",
    "Y": "игрек",
    "N": "эн",
    "A": "а",
    "B": "бэ",
    "E": "е",
    "F": "эф",
    "K": "ка",
    "M": "эм",
    "O": "о",
    "T": "тэ",
    "a": "а",
    "b": "бэ",
    "c": "цэ",
    "d": "дэ",
    "e": "е",
    "f": "эф",
    "g": "жэ",
    "h": "аш",
    "i": "и",
    "j": "джей",
    "k": "ка",
    "l": "эль",
    "m": "эм",
    "n": "эн",
    "p": "пэ",
    "q": "ку",
    "r": "эр",
    "s": "эс",
    "t": "тэ",
    "u": "у",
    "v": "вэ",
    "w": "дубль-вэ",
    "x": "икс",
    "y": "игрек",
    "z": "зэт",
}

_BAYT_LETTERS: dict[str, str] = {
    **{k: v for k, v in _MATH_LETTERS.items() if k != "D"},
    "D": "дэ",
    "H": "аш",
    "L": "эль",
    "W": "дубль-вэ",
    "X": "икс",
    "Z": "зэт",
}

_MATH_LETTER_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(rf"(?<![A-Za-zА-Яа-яЁё]){re.escape(ch)}(?![A-Za-zА-Яа-яЁё])"), repl)
    for ch, repl in _MATH_LETTERS.items()
]

_BAYT_LETTER_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(rf"(?<![A-Za-zА-Яа-яЁё]){re.escape(ch)}(?![A-Za-zА-Яа-яЁё])"), repl)
    for ch, repl in _BAYT_LETTERS.items()
]

_CELL_LETTER_RU = {"A": "А", "B": "Бэ", "C": "Цэ"}

_TERM_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\brange\s*\(\s*\)", re.IGNORECASE), "рэйндж"),
    (re.compile(r"\brange\b", re.IGNORECASE), "рэйндж"),
    (re.compile(r"\bpython\b", re.IGNORECASE), "Пит+он"),
    (re.compile(r"\bwhile\b", re.IGNORECASE), "вайл"),
    (re.compile(r"\blru_cache\b", re.IGNORECASE), "эл эр у кэш"),
    (re.compile(r"\bto_base\b", re.IGNORECASE), "ту бэйс"),
    (re.compile(r"\bitertools\b", re.IGNORECASE), "итертулз"),
    (re.compile(r"\bproduct\b", re.IGNORECASE), "продакт"),
    (re.compile(r"\bfnmatch\b", re.IGNORECASE), "эф эн матч"),
    (re.compile(r"\blambda\b", re.IGNORECASE), "лямбда"),
    (re.compile(r"\bcontinue\b", re.IGNORECASE), "континью"),
    (re.compile(r"\breturn\b", re.IGNORECASE), "ритёрн"),
    (re.compile(r"\breplace\b", re.IGNORECASE), "риплэйс"),
    (re.compile(r"\bcount\b", re.IGNORECASE), "каунт"),
    (re.compile(r"\bsplit\b", re.IGNORECASE), "сплит"),
    (re.compile(r"\bbreak\b", re.IGNORECASE), "брэйк"),
    (re.compile(r"\belif\b", re.IGNORECASE), "элиф"),
    (re.compile(r"\belse\b", re.IGNORECASE), "элс"),
    (re.compile(r"\bnot\b", re.IGNORECASE), "нот"),
    (re.compile(r"\bdef\b", re.IGNORECASE), "дэф"),
    (re.compile(r"\bbin\s*\(\s*\)", re.IGNORECASE), "бин"),
    (re.compile(r"\bbin\b", re.IGNORECASE), "бин"),
    (re.compile(r"\bint\s*\(\s*\)", re.IGNORECASE), "инт"),
    (re.compile(r"\bint\b", re.IGNORECASE), "инт"),
    (re.compile(r"\boct\s*\(\s*\)", re.IGNORECASE), "окт"),
    (re.compile(r"\boct\b", re.IGNORECASE), "окт"),
    (re.compile(r"\bhex\s*\(\s*\)", re.IGNORECASE), "хекс"),
    (re.compile(r"\bhex\b", re.IGNORECASE), "хекс"),
    (re.compile(r"\babs\s*\(\s*\)", re.IGNORECASE), "абэ эс"),
    (re.compile(r"\babs\b", re.IGNORECASE), "модуль"),
    (re.compile(r"\bset\s*\(\s*\)", re.IGNORECASE), "сэт"),
    (re.compile(r"\bset\b", re.IGNORECASE), "сэт"),
    (re.compile(r"\bceil\b", re.IGNORECASE), "сил"),
    (re.compile(r"\bprint\s*\(\s*\)", re.IGNORECASE), "принт"),
    (re.compile(r"\bprint\b", re.IGNORECASE), "принт"),
    (re.compile(r"\bstep\b", re.IGNORECASE), "стэп"),
    (re.compile(r"\bauto\b", re.IGNORECASE), "авто"),
    (re.compile(r"\bcur\b", re.IGNORECASE), "кур"),
    (re.compile(r"\bbest\b", re.IGNORECASE), "бэст"),
    (re.compile(r"\bpref\b", re.IGNORECASE), "преф"),
    (re.compile(r"\bdivs\b", re.IGNORECASE), "дивс"),
    (re.compile(r"\bcnt\b", re.IGNORECASE), "счётчик"),
    (re.compile(r"\bres\b", re.IGNORECASE), "рез"),
    (re.compile(r"\bkey\b", re.IGNORECASE), "кей"),
    (re.compile(r"\bbase\b", re.IGNORECASE), "бэйс"),
    (re.compile(r"\bmath\b", re.IGNORECASE), "математика"),
    (re.compile(r"\bUTF\b", re.IGNORECASE), "ю тэ эф"),
    (re.compile(r"\bIPv4\b", re.IGNORECASE), "ай пи вэ четыре"),
    (re.compile(r"\bIP\b"), "ай пи"),
    (re.compile(r"\bURL\b", re.IGNORECASE), "ю эр эль"),
    (re.compile(r"\bWindows\b", re.IGNORECASE), "виндоус"),
    (re.compile(r"\bLinux\b", re.IGNORECASE), "линукс"),
    (re.compile(r"\bhttps\b", re.IGNORECASE), "эйч ти ти пи эс"),
    (re.compile(r"\bhttp\b", re.IGNORECASE), "эйч ти ти пи"),
    (re.compile(r"\bftp\b", re.IGNORECASE), "эф ти пи"),
    (re.compile(r"\bYES\b"), "йес"),
    (re.compile(r"\bNO\b"), "ноу"),
    (re.compile(r"\bdocx\b", re.IGNORECASE), "док икс"),
    (re.compile(r"\brtf\b", re.IGNORECASE), "эр тэ эф"),
    (re.compile(r"\bpdf\b", re.IGNORECASE), "пэ дэ эф"),
    (re.compile(r"\btxt\b", re.IGNORECASE), "тэ икс тэ"),
    (re.compile(r"\bbak\b", re.IGNORECASE), "бак"),
    (re.compile(r"\bdat\b", re.IGNORECASE), "дат"),
    (re.compile(r"\bAB\b"), "а бэ"),
    (re.compile(r"\bAC\b"), "а цэ"),
    (re.compile(r"\bBA\b"), "бэ а"),
    (re.compile(r"\bAA\b"), "а а"),
    (re.compile(r"\bAAA\b"), "а а а"),
    (re.compile(r"\bFF\b"), "эф эф"),
    (re.compile(r"\bsin\b", re.IGNORECASE), "с+инус"),
    (re.compile(r"\bcos\b", re.IGNORECASE), "к+осинус"),
    (re.compile(r"\btg\b", re.IGNORECASE), "т+ангенс"),
    (re.compile(r"\blog(?=\s|\d|_|\(|[а-яё]|$)", re.IGNORECASE), "логар+ифм"),
    (re.compile(r"\bdp\b", re.IGNORECASE), "дэ пэ"),
    (re.compile(r"\ball\s*\(\s*\)", re.IGNORECASE), "ол"),
    (re.compile(r"\ball\b", re.IGNORECASE), "ол"),
    (re.compile(r"\bany\s*\(\s*\)", re.IGNORECASE), "эни"),
    (re.compile(r"\bany\b", re.IGNORECASE), "эни"),
    (re.compile(r"\bpermutations\b", re.IGNORECASE), "пермутейшнз"),
    (re.compile(r"\bRecursionError\b", re.IGNORECASE), "рекуршн эррор"),
    (re.compile(r"\bsetrecursionlimit\b", re.IGNORECASE), "сэт рекуршн лимит"),
    (re.compile(r"\bfunctools\b", re.IGNORECASE), "фанктулз"),
    (re.compile(r"\bsorted\b", re.IGNORECASE), "сортид"),
    (re.compile(r"\balphabet\b", re.IGNORECASE), "алфабет"),
    (re.compile(r"\brepeat\b", re.IGNORECASE), "рипит"),
    (re.compile(r"\benumerate\b", re.IGNORECASE), "энумерейт"),
    (re.compile(r"\bstart\b", re.IGNORECASE), "старт"),
    (re.compile(r"\btarget\b", re.IGNORECASE), "таргет"),
    (re.compile(r"\bnxt\b", re.IGNORECASE), "нэкст"),
    (re.compile(r"\btxtx\b", re.IGNORECASE), "тэ икс тэ икс"),
    (re.compile(r"\bege\b", re.IGNORECASE), "егэ"),
    (re.compile(r"\bru\b", re.IGNORECASE), "ру"),
    (re.compile(r"\bsys\b", re.IGNORECASE), "сис"),
    (re.compile(r"\bctg\b", re.IGNORECASE), "кот+ангенс"),
    (re.compile(r"\bmin\b", re.IGNORECASE), "м+инимум"),
    (re.compile(r"\bmax\b", re.IGNORECASE), "м+аксимум"),
    (re.compile(r"\bfor\b", re.IGNORECASE), "фор"),
    (re.compile(r"\bin\b", re.IGNORECASE), "ин"),
    (re.compile(r"\bif\b", re.IGNORECASE), "иф"),
    (re.compile(r"\band\b", re.IGNORECASE), "энд"),
    (re.compile(r"\bor\b", re.IGNORECASE), "ор"),
    (re.compile(r"\blen\s*\(\s*\)", re.IGNORECASE), "лэн"),
    (re.compile(r"\blen\b", re.IGNORECASE), "лэн"),
    (re.compile(r"\bsum\s*\(\s*\)", re.IGNORECASE), "сам"),
    (re.compile(r"\bsum\b", re.IGNORECASE), "сам"),
    (re.compile(r"\binput\s*\(\s*\)", re.IGNORECASE), "инпут"),
    (re.compile(r"\binput\b", re.IGNORECASE), "инпут"),
    (re.compile(r"\bNone\b"), "нан"),
    (re.compile(r"\bTrue\b"), "тру"),
    (re.compile(r"\bFalse\b"), "фолс"),
]

_STRESS_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b" + stem, re.IGNORECASE), stressed)
    for stem, stressed in (
        ("дискриминант", "дискримин+ант"),
        ("логарифм", "логар+ифм"),
        ("коэффициент", "коэффици+ент"),
        ("гипотенуз", "гипотен+уз"),
        ("катет", "к+атет"),
        ("экстремум", "экстр+емум"),
        ("стереометри", "стереом+етри"),
        ("планиметри", "планим+етри"),
        ("тригонометри", "тригоном+етри"),
        ("асимптот", "асимпт+от"),
        ("рекурси", "рек+урси"),
        ("итераци", "итер+аци"),
        ("импликаци", "имплик+аци"),
        ("эквивалентн", "эквивал+ентн"),
        ("кодировк", "кодир+овк"),
        ("трассировк", "трассир+овк"),
        ("прогресси", "прогр+есси"),
        ("знаменател", "знамен+ател"),
        ("числител", "числ+ител"),
        ("неравенств", "нер+авенств"),
        ("уравнени", "уравн+ени"),
        ("производн", "произв+одн"),
        ("параметр", "пар+аметр"),
        ("пирамид", "пирам+ид"),
        ("цилиндр", "цил+индр"),
        ("вероятност", "веро+ятност"),
        ("медиан", "меди+ан"),
        ("двоичн", "дво+ичн"),
        ("шестнадцатеричн", "шестнадцатер+ичн"),
    )
]


def normalize_speech_text(text: str, mascot: str = "pifagor") -> str:
    s = _TAG_RE.sub(" ", text or "")
    # 1. LaTeX constructs & braces before stripping Markdown/symbols
    s = s.replace("{,}", ",")
    for _ in range(3):
        s_next = _LATEX_DFRAC_RE.sub(r" \1 делить на \2 ", s)
        s_next = _LATEX_SQRT_RE.sub(r" корень из \1 ", s_next)
        s_next = _LATEX_TEXT_RE.sub(r" \1 ", s_next)
        if s_next == s:
            break
        s = s_next
    s = s.replace("\\cdot", " умножить на ").replace("\\times", " умножить на ").replace("$", "")
    # 2. Python exponentiation ** BEFORE stripping Markdown bold **
    s = _PY_POW_RE.sub(" в степени ", s)
    s = _MD_RE.sub("", s)
    # 3. Modulus |expr| and Euler-Venn | / &
    s = _MODULUS_RE.sub(r" модуль \1 ", s)
    s = _MODULUS_WS_RE.sub(lambda m: f" или " if m.group(1).strip() == "" else f" модуль {m.group(1)} ", s)
    s = s.replace(" | ", " или ").replace("|", " или ")
    s = s.replace("&", " и ")
    # 4. Multi-char & single-char operators BEFORE _STRESS_PATTERNS introduces + stress marks!
    s = s.replace("//", " двойной слеш " if mascot == "bayt" else " нацело разделить на ")
    s = s.replace("+=", " плюс равно ").replace("-=", " минус равно ").replace("*=", " умножить равно ")
    s = s.replace("==", " двойное равно ").replace("!=", " не равно ")
    s = s.replace("<=", " меньше или равно ").replace(">=", " больше или равно ")
    s = re.sub(r"\^2(?![0-9])", " в квадрате ", s)
    s = re.sub(r"\^3(?![0-9])", " в кубе ", s)
    s = _POW_PAREN_RE.sub(r" в степени \1 ", s)
    s = _POW_SIMPLE_RE.sub(r" в степени \1 ", s)
    s = _PCT_ADJ_RE.sub(r"\1-процентн", s)
    s = _PCT_NUM_RE.sub(r"\1 процентов", s)
    s = s.replace("%", " процент ")
    s = s.replace("0/1", "ноль или один")
    s = _WORD_SLASH_RE.sub(r"\1 и \2", s)
    s = s.replace("/", " делить на ")
    s = s.replace("=", " равно ")
    s = s.replace("+", " плюс ")
    s = s.replace(">", " больше ").replace("<", " меньше ")
    s = _SLICE_2_RE.sub(" срез со второго символа ", s)
    s = _SLICE_GEN_RE.sub(lambda m: f" {m.group(1)} до {m.group(2)} " if m.group(1) or m.group(2) else " ", s)
    s = s.replace("[", " ").replace("]", " ").replace("{", " ").replace("}", " ").replace("\\", " ")
    # 5. Math Unicode symbols
    for src, dst in _MATH_REPLACEMENTS:
        s = s.replace(src, dst)
    # 6. Keywords, Python builtins, abbreviations (BEFORE replacing underscore)
    for pat, repl in _TERM_PATTERNS:
        s = pat.sub(repl, s)
    s = s.replace("_", " ")
    # 7. Math combos, spreadsheet cell refs, and single-letter Latin vars
    for pat, repl in _MATH_COMBOS:
        s = pat.sub(repl, s)
    s = _CELL_REF_RE.sub(lambda m: f"{_CELL_LETTER_RU.get(m.group(1).upper(), m.group(1))} {m.group(2)}", s)
    letter_pats = _BAYT_LETTER_PATTERNS if mascot == "bayt" else _MATH_LETTER_PATTERNS
    for pat, repl in letter_pats:
        s = pat.sub(repl, s)
    # 8. Stress marks LAST so '+' before Russian vowels is preserved intact
    for pat, repl in _STRESS_PATTERNS:
        s = pat.sub(repl, s)
    s = _WS_RE.sub(" ", s).strip()
    return s[:2500]


def _split_text_chunks(text: str, max_len: int = 190) -> list[str]:
    text = text.strip()
    if len(text) <= max_len:
        return [text] if text else []

    sentences = [p.strip() for p in re.split(r"(?<=[.!?…;])\s+", text) if p.strip()]
    chunks: list[str] = []
    cur = ""
    for sent in sentences:
        if len(sent) > max_len:
            if cur:
                chunks.append(cur)
                cur = ""
            parts = [p.strip() for p in re.split(r"(?<=,)\s+", sent) if p.strip()]
            sub = ""
            for part in parts:
                if len(part) > max_len:
                    if sub:
                        chunks.append(sub)
                        sub = ""
                    for word in part.split():
                        if not sub:
                            sub = word
                        elif len(sub) + 1 + len(word) <= max_len:
                            sub = f"{sub} {word}"
                        else:
                            chunks.append(sub)
                            sub = word
                elif not sub:
                    sub = part
                elif len(sub) + 1 + len(part) <= max_len:
                    sub = f"{sub} {part}"
                else:
                    chunks.append(sub)
                    sub = part
            if sub:
                chunks.append(sub)
        elif not cur:
            cur = sent
        elif len(cur) + 1 + len(sent) <= max_len:
            cur = f"{cur} {sent}"
        else:
            chunks.append(cur)
            cur = sent
    if cur:
        chunks.append(cur)
    return chunks


def _extract_v3_mp3(raw_text: str) -> bytes:
    chunks: list[bytes] = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        b64 = ((obj.get("result") or {}).get("audioChunk") or {}).get("data")
        if b64:
            chunks.append(base64.b64decode(b64))
    return b"".join(chunks)


def synthesize_speech(text: str, mascot: str = "pifagor") -> tuple[bytes, str, bool, str]:
    norm = normalize_speech_text(text, mascot=mascot)
    if not norm:
        raise RuntimeError("Empty speech text")

    voice = settings.YANDEX_TTS_VOICE_INF if mascot == "bayt" else settings.YANDEX_TTS_VOICE_MATH
    role, speed = VOICE_STYLE_PRESETS.get(voice, (None, 1.05))
    cache_dir = Path(settings.MEDIA_DIR) / "tts"
    digest = hashlib.sha256(f"v4ru:{voice}:{role}:{speed}:{norm}".encode("utf-8")).hexdigest()
    cache_path = cache_dir / f"{digest}.mp3"

    if cache_path.is_file() and cache_path.stat().st_size > 100:
        return cache_path.read_bytes(), "audio/mpeg", True, voice

    api_key = (settings.YANDEX_TTS_API_KEY or settings.LLM_FALLBACK_API_KEY).strip()
    if not api_key:
        raise RuntimeError("Yandex TTS API key not configured")

    headers = {
        "Authorization": f"Api-Key {api_key}",
        "Content-Type": "application/json",
    }
    if settings.YANDEX_FOLDER_ID.strip():
        headers["x-folder-id"] = settings.YANDEX_FOLDER_ID.strip()

    hints: list[dict[str, object]] = [{"voice": voice}]
    if role:
        hints.append({"role": role})
    hints.append({"speed": speed})

    parts = _split_text_chunks(norm, max_len=190)
    mp3_parts: list[bytes] = []
    with httpx.Client(timeout=30.0) as client:
        for chunk_text in parts:
            payload = {
                "model": "livetts",
                "text": chunk_text,
                "outputAudioSpec": {
                    "containerAudio": {
                        "containerAudioType": "MP3",
                    }
                },
                "loudnessNormalizationType": "LUFS",
                "hints": hints,
            }
            resp = client.post(YANDEX_TTS_V3_URL, headers=headers, json=payload)
            if resp.status_code >= 400:
                body_preview = resp.text[:400]
                logger.warning("Yandex TTS v3 error HTTP %s (voice=%s, len=%s): %s", resp.status_code, voice, len(chunk_text), body_preview)
                resp.raise_for_status()
            part_audio = _extract_v3_mp3(resp.text)
            if part_audio:
                mp3_parts.append(part_audio)

    audio = b"".join(mp3_parts)

    if len(audio) < 100:
        raise RuntimeError(f"Yandex TTS v3 returned unexpectedly small audio ({len(audio)} bytes)")

    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(".mp3.tmp")
    tmp_path.write_bytes(audio)
    tmp_path.replace(cache_path)
    return audio, "audio/mpeg", False, voice
