from src.classifier import classify_marks, remove_close_duplicates


def test_removes_exact_and_close_duplicates():
    assert remove_close_duplicates(["07:31", "07:31", "07:32", "13:24"]) == ["07:31", "13:24"]


def test_four_or_more_marks():
    result = classify_marks(["07:31", "14:18", "14:55", "14:55", "17:07"])
    assert result.as_row() == ["07:31", "14:18", "14:55", "17:07"]


def test_three_marks_with_exit():
    result = classify_marks(["07:14", "13:24", "17:03"])
    assert result.as_row() == ["07:14", "13:24", "", "17:03"]


def test_three_marks_without_exit():
    result = classify_marks(["07:30", "13:40", "14:34"])
    assert result.as_row() == ["07:30", "13:40", "14:34", ""]


def test_two_marks_with_exit():
    result = classify_marks(["07:22", "17:00"])
    assert result.as_row() == ["07:22", "", "", "17:00"]


def test_one_mark():
    result = classify_marks(["07:26"])
    assert result.as_row() == ["07:26", "", "", ""]


def test_single_exit_mark_uses_exit_window():
    result = classify_marks(["17:00"])
    assert result.as_row() == ["", "", "", "17:00"]


def test_lunch_and_exit_without_entry_do_not_shift_left():
    result = classify_marks(["13:23", "14:23", "16:00"])
    assert result.as_row() == ["", "13:23", "14:23", "16:00"]
