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
