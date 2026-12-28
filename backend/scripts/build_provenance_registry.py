#!/usr/bin/env python3
"""Generate docs/content-provenance-registry.md from actual Git history.

Strict honesty rules:
- Zero invented authors, contracts, legal conclusions, or evidence hashes.
- Git commit authors reflect repository committers only, NOT legal rights holders.
"""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "content-provenance-registry.md"


def _git_first_commit(rel_path: str) -> tuple[str, str, str]:
    try:
        out = subprocess.check_output(
            ["git", "log", "--diff-filter=A", "--follow", "--format=%h|%ad|%an", "--date=short", "-n", "1", "--", rel_path],
            cwd=REPO,
            text=True,
            encoding="utf-8",
            errors="replace",
        ).strip()
        if not out:
            out = subprocess.check_output(
                ["git", "log", "--reverse", "--format=%h|%ad|%an", "--date=short", "--", rel_path],
                cwd=REPO,
                text=True,
                encoding="utf-8",
                errors="replace",
            ).strip().splitlines()[0]
        parts = out.split("|", 2)
        if len(parts) == 3:
            return parts[0], parts[1], parts[2]
    except Exception:
        pass
    return "n/a", "n/a", "не подтверждён"


def _extract_gen_funcs(path: Path) -> list[tuple[str, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out: list[tuple[str, str]] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("_gen_"):
            out.append((node.name, f"{path.name}:L{node.lineno}"))
    return out


def _extract_lecture_topics(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    keys: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and isinstance(node.value, ast.Dict):
                    for k in node.value.keys:
                        if isinstance(k, ast.Constant) and isinstance(k.value, str):
                            if any(k.value.startswith(p) for p in ("math-", "inf-", "oge-math-", "oge-inf-")):
                                keys.append(k.value)
    return sorted(set(keys))


def main() -> int:
    gen_files = sorted((REPO / "backend" / "app").glob("generators*.py"))
    lec_files = [
        REPO / "backend" / "app" / name
        for name in (
            "lecture_math1_full.py",
            "lectures_intro_full.py",
            "lectures_ege_full.py",
            "lectures_ege_batch2.py",
            "lectures_ege_batch3.py",
            "lectures_ege_batch4.py",
            "lectures_oge_math_full.py",
            "lectures_oge_inf_full.py",
            "lectures_worked_examples.py",
            "lecture_pedagogy.py",
        )
        if (REPO / "backend" / "app" / name).is_file()
    ]

    lines: list[str] = [
        "# Реестр происхождения контента («без Шпор», этап 2)",
        "",
        "> **Важно:** данные ниже собраны автоматически из реальной истории Git репозитория `Olegbolya/EGE`.",
        "> Поле «Автор вклада (Git)» отражает только автора коммита в репозитории и **НЕ является юридическим подтверждением авторских прав** или служебного задания.",
        "> Договоры, акты передачи прав, отчуждения и результаты юридической экспертизы **отсутствуют / не подтверждены**.",
        "",
        "## 1. Генераторы задач (`backend/app/generators*.py`)",
        "",
        "| ID семейства / функции | Файл | Функция | Технический источник | Первый коммит | Дата | Автор вклада (Git) | Доказательство прав | Ограничения | Статус |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]

    gen_count = 0
    for gf in gen_files:
        rel = gf.relative_to(REPO).as_posix()
        sha, dt, author = _git_first_commit(rel)
        funcs = _extract_gen_funcs(gf)
        if not funcs:
            lines.append(
                f"| `{gf.stem}` | `{rel}` | модуль | `internal_template` | `{sha}` | {dt} | {author} | нет | без `external_ai` и коммерч. публикации | `unverified / staged (dev only)` |"
            )
            gen_count += 1
            continue
        for fname, loc in funcs:
            fam = fname.replace("_gen_", "")
            lines.append(
                f"| `{fam}` | `{rel}` ({loc}) | `{fname}` | `internal_template` | `{sha}` | {dt} | {author} | нет | без `external_ai`, без договора | `unverified / staged (dev only)` |"
            )
            gen_count += 1

    lines.extend([
        "",
        f"Всего записей генераторов: **{gen_count}**.",
        "",
        "## 2. Лекционные модули, разборы и педагогика",
        "",
        "| ID модуля | Файл | Темы | Технический источник | Первый коммит | Дата | Автор вклада (Git) | Доказательство прав | Ограничения | Статус |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ])

    for lf in lec_files:
        rel = lf.relative_to(REPO).as_posix()
        sha, dt, author = _git_first_commit(rel)
        topics = _extract_lecture_topics(lf)
        topics_str = ", ".join(f"`{t}`" for t in topics) if topics else "служебный / сквозной модуль"
        lines.append(
            f"| `{lf.stem}` | `{rel}` | {topics_str} | `internal_template` | `{sha}` | {dt} | {author} | нет | требуется юр. проверка + ревью озвучки | `unverified / staged (dev only)` |"
        )

    editorial_dir = REPO / "backend" / "app" / "editorial"
    if editorial_dir.is_dir():
        for ef in sorted(editorial_dir.glob("*.py")):
            rel = ef.relative_to(REPO).as_posix()
            sha, dt, author = _git_first_commit(rel)
            lines.append(
                f"| `editorial/{ef.stem}` | `{rel}` | редакторские блоки этапа 2 | `internal_template` | `{sha}` | {dt} | {author} | нет | без юр. подтверждения | `draft / dev only` |"
            )

    lines.extend([
        "",
        "## 3. Статические демонстрационные наборы на фронтенде",
        "",
        "| ID набора | Файл | Назначение | Источник | Первый коммит | Дата | Автор вклада (Git) | Доказательство прав | Ограничения | Статус |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ])

    for name, rel in [
        ("EXAMQ / DIAGQ", "backend/app/landing_demos.json"),
        ("CHAT / MTASKS / CTASKS / SAMPLES", "backend/app/landing_widgets.js"),
        ("SVG-маскоты (Пифагор, Байт)", "site/app/mascots.js"),
    ]:
        p = REPO / rel
        if p.is_file():
            sha, dt, author = _git_first_commit(rel)
            lines.append(
                f"| `{name}` | `{rel}` | витрина / демо / UI | `legacy_unknown` | `{sha}` | {dt} | {author} | нет | не проверены на заимствования; не для комм. запуска без ревью | `unverified / dev only` |"
            )

    lines.extend([
        "",
        "## 4. Открытые юридические вопросы (не закрываются кодом)",
        "",
        "1. Наличие подписанных договоров / служебных заданий / отчуждения прав на код, тексты лекций, шаблоны задач и SVG-персонажей.",
        "2. Проверка всех текстов на отсутствие заимствований из защищённых источников (ФИПИ, пособия, открытые банки с несовместимыми лицензиями).",
        "3. Условия лицензий используемых LLM/TTS провайдеров (DeepSeek, YandexGPT, Yandex SpeechKit) и согласие на обработку/отправку фрагментов во внешний ИИ.",
        "4. Права на коммерческое использование сгенерированных аудиозаписей SpeechKit в платных тарифах.",
        "5. Формальные требования к публичной оферте, политике ПДн (152-ФЗ), согласию родителей для несовершеннолетних и маркировке рекламы.",
        "",
    ])

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT} ({len(lines)} lines, {gen_count} generator entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
