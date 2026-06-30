from __future__ import annotations

from dataclasses import dataclass

from src.classifier import remove_close_duplicates
from src.parser import Records, name_key


@dataclass(frozen=True)
class ValidationSummary:
    employee_count: int
    date_count: int
    generated_rows: int
    employees_without_id: list[str]
    single_mark_days: list[str]
    two_mark_days: list[str]


def build_validation_summary(
    records: Records,
    output_rows: list[list[str]],
    employee_ids: dict[str, str],
) -> ValidationSummary:
    employees_without_id: list[str] = []

    single_mark_days: list[str] = []
    two_mark_days: list[str] = []
    date_count = 0

    for name, dates in records.items():
        for mark_date, marks in dates.items():
            date_count += 1
            cleaned = remove_close_duplicates(marks)
            if len(cleaned) == 1:
                single_mark_days.append(f"{name} / {mark_date} / {cleaned[0]}")
            elif len(cleaned) == 2:
                two_mark_days.append(f"{name} / {mark_date} / {' / '.join(cleaned)}")

    return ValidationSummary(
        employee_count=len(records),
        date_count=date_count,
        generated_rows=len([row for row in output_rows if any(row)]),
        employees_without_id=employees_without_id,
        single_mark_days=single_mark_days,
        two_mark_days=two_mark_days,
    )
