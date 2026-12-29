from app.lecture_sync import _spoken_line_match


def test_spoken_anchor_uses_actual_inflection():
    assert _spoken_line_match("к тангенсу", 2, "тангенс", "", [], 0, 10) == (2, "тангенсу")
    assert _spoken_line_match("отделим", 2, "дели", "", [], 0, 7) == (-1, "")


def test_label_must_be_unique_and_in_window():
    rows = ["Площадь круга", "Длина окружности"]
    speech = "начнём с площади"
    assert _spoken_line_match(speech, -1, "", rows[0], rows, 0, 20) == (9, "площади")
    assert _spoken_line_match(speech, -1, "", rows[0], rows, 0, 8) == (-1, "")
    rows.append("Площадь квадрата")
    assert _spoken_line_match(speech, -1, "", rows[0], rows, 0, 20) == (-1, "")


def test_narration_is_current_and_spoken():
    from app.lectures import LECTURES
    from app.lecture_narration import NARRATION, board_revision
    from app.tts_service import normalize_speech_text, strip_stress_marks
    import re

    rows = {s["id"]: s for topic in LECTURES.values() for s in topic["segments"]}
    for sid, (revision, phrases) in NARRATION.items():
        seg = rows[sid]
        assert board_revision(seg) == revision, sid
        assert [a["narration"] for a in seg["line_anchors"]] == phrases
        text = " ".join(re.findall("[а-яa-z0-9]+", seg["narration_text"].replace("ё", "е")))
        assert any(phrases) and all(not p or f" {p} " in f" {text} " for p in phrases), sid

    spoken = strip_stress_marks(normalize_speech_text("Дискримин+ант, два + три"))
    assert "дискриминант" in spoken and "два плюс три" in spoken
