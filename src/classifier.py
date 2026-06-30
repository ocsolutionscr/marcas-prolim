from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time


@dataclass(frozen=True)
class ClassifiedMarks:
    entry: str = ""
    lunch_out: str = ""
    lunch_in: str = ""
    exit: str = ""

    def as_row(self) -> list[str]:
        return [self.entry, self.lunch_out, self.lunch_in, self.exit]


def normalize_time(value: object) -> str | None:
    if value is None:
        return None

    if isinstance(value, datetime):
        return value.strftime("%H:%M")

    if isinstance(value, time):
        return value.strftime("%H:%M")

    text = str(value).strip()
    if not text or text.lower() in {"--", "absent", "none", "nan"}:
        return None

    for fmt in ("%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p"):
        try:
            return datetime.strptime(text, fmt).strftime("%H:%M")
        except ValueError:
            pass

    return None


def split_times(value: object) -> list[str]:
    if value is None:
        return []

    if isinstance(value, (datetime, time)):
        normalized = normalize_time(value)
        return [normalized] if normalized else []

    text = str(value).strip()
    if not text or text.lower() in {"--", "absent", "none", "nan"}:
        return []

    parts = (
        text.replace("/", " ")
        .replace(",", " ")
        .replace("\n", " ")
        .replace("\t", " ")
        .split()
    )
    return [time_text for part in parts if (time_text := normalize_time(part))]


def remove_close_duplicates(times: list[str], threshold_minutes: int = 5) -> list[str]:
    parsed = sorted(datetime.strptime(t, "%H:%M") for t in times)
    cleaned: list[datetime] = []

    for mark in parsed:
        if not cleaned:
            cleaned.append(mark)
            continue

        diff_minutes = (mark - cleaned[-1]).total_seconds() / 60
        if diff_minutes > threshold_minutes:
            cleaned.append(mark)

    return [mark.strftime("%H:%M") for mark in cleaned]


def classify_marks(times: list[str]) -> ClassifiedMarks:
    cleaned = remove_close_duplicates(times)

    if not cleaned:
        return ClassifiedMarks()

    by_window = _classify_by_time_windows(cleaned)
    if by_window:
        return by_window

    return _classify_by_position(cleaned)


def _classify_by_time_windows(times: list[str]) -> ClassifiedMarks | None:
    entry_marks = [mark for mark in times if "04:00" <= mark <= "10:00"]
    lunch_marks = [mark for mark in times if "11:00" <= mark <= "15:30"]
    exit_marks = [mark for mark in times if "16:00" <= mark <= "23:00"]

    if not entry_marks and not lunch_marks and not exit_marks:
        return None

    lunch_out = lunch_marks[0] if lunch_marks else ""
    lunch_in = lunch_marks[1] if len(lunch_marks) > 1 else ""

    return ClassifiedMarks(
        entry=entry_marks[0] if entry_marks else "",
        lunch_out=lunch_out,
        lunch_in=lunch_in,
        exit=exit_marks[-1] if exit_marks else "",
    )


def _classify_by_position(cleaned: list[str]) -> ClassifiedMarks:
    if len(cleaned) == 1:
        return ClassifiedMarks(entry=cleaned[0])

    if len(cleaned) == 2:
        if cleaned[1] >= "15:00":
            return ClassifiedMarks(entry=cleaned[0], exit=cleaned[1])
        return ClassifiedMarks(entry=cleaned[0], lunch_out=cleaned[1])

    if len(cleaned) == 3:
        if cleaned[-1] >= "15:00":
            return ClassifiedMarks(entry=cleaned[0], lunch_out=cleaned[1], exit=cleaned[-1])
        return ClassifiedMarks(entry=cleaned[0], lunch_out=cleaned[1], lunch_in=cleaned[-1])

    return ClassifiedMarks(
        entry=cleaned[0],
        lunch_out=cleaned[1],
        lunch_in=cleaned[2],
        exit=cleaned[-1],
    )
