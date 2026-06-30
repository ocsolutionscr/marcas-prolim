from __future__ import annotations

from collections import OrderedDict
from io import BytesIO
from typing import BinaryIO

from openpyxl import Workbook, load_workbook

from src.classifier import classify_marks
from src.formatter import apply_output_format
from src.parser import Records, name_key


def build_output_rows(records: Records, employee_ids: dict[str, str]) -> list[list[str]]:
    rows: list[list[str]] = []

    for employee_name in _ordered_employee_names(records, employee_ids):
        employee_key = name_key(employee_name)
        employee_id = employee_ids.get(employee_key, "0")
        label = f"ID: {employee_id} - {employee_name}"
        rows.append(["", label, "ENTRADA", "ALMUERZO", "ALMUERZO", "SALIDA"])

        for mark_date in _sorted_dates(records[employee_name]):
            classified = classify_marks(records[employee_name][mark_date])
            rows.append(["", mark_date, *classified.as_row()])

        rows.append(["", "", "", "", "", ""])

    return rows


def build_output_workbook(
    records: Records,
    employee_ids: dict[str, str],
    template_file: BinaryIO | None = None,
) -> tuple[BytesIO, list[list[str]]]:
    rows = build_output_rows(records, employee_ids)

    if template_file:
        workbook = load_workbook(template_file)
        sheet = workbook.active
        sheet.delete_rows(1, sheet.max_row)
    else:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Marcas"

    for row in rows:
        sheet.append(row)

    apply_output_format(sheet)

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output, rows


def _ordered_employee_names(records: Records, employee_ids: dict[str, str]) -> list[str]:
    remaining = OrderedDict((name, None) for name in records.keys())
    ordered: list[str] = []

    for template_key in employee_ids:
        match = next((name for name in remaining if name_key(name) == template_key), None)
        if match:
            ordered.append(match)
            remaining.pop(match)

    ordered.extend(remaining.keys())
    return ordered


def _sorted_dates(dates: dict[str, list[str]]) -> list[str]:
    return sorted(dates, key=lambda value: (value[6:10], value[3:5], value[0:2]))
