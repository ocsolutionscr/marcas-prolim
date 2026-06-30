from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pandas as pd
from openpyxl import load_workbook

from src.classifier import split_times

Records = dict[str, dict[str, list[str]]]


ABSENT_VALUES = {"", "--", "absent", "none", "nan"}
SUMMARY_MARK_ROWS = {"clock time", "timetable 1 attendance records"}
IGNORED_SUMMARY_ROWS = {"timetable 1 check-in/out times"}


def normalize_name(value: object) -> str:
    text = "" if value is None else str(value)
    return " ".join(text.strip().split())


def name_key(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()


def normalize_date(value: object) -> str | None:
    if value is None:
        return None

    if isinstance(value, datetime):
        return value.strftime("%d-%m-%Y")

    if isinstance(value, date):
        return value.strftime("%d-%m-%Y")

    text = str(value).strip()
    if not text or text.lower() in ABSENT_VALUES:
        return None

    short_date = re.fullmatch(r"(\d{1,2})[-/](\d{1,2})", text)
    if short_date:
        day, month = short_date.groups()
        return f"{int(day):02d}-{int(month):02d}-{datetime.now().year}"

    parsed = pd.to_datetime(text, dayfirst=True, errors="coerce")
    if pd.isna(parsed):
        parsed = pd.to_datetime(text, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%d-%m-%Y")


def detect_file_type(file: BinaryIO, file_name: str | None = None) -> str:
    df = _read_table(file, file_name)
    columns = {_clean_column(col) for col in df.columns}
    if df.empty or not columns:
        raise ValueError(
            "No pude identificar la fila de encabezados. "
            "El archivo debe traer Full Name/Date/Time, First Name/Last Name/Date/Time, "
            "o First Name/Last Name/Type."
        )

    has_name = "full name" in columns or {"first name", "last name"}.issubset(columns)
    if has_name and {"date", "time"}.issubset(columns):
        return "transaction"
    if "type" in columns and ({"first name", "last name"}.issubset(columns) or "full name" in columns):
        return "attendance_summary"
    raise ValueError(
        "No pude identificar el tipo de archivo. "
        f"Columnas detectadas: {', '.join(str(col) for col in df.columns)}"
    )


def parse_attendance_file(file: BinaryIO, file_name: str | None = None) -> Records:
    file.seek(0)
    file_type = detect_file_type(file, file_name)
    file.seek(0)
    if file_type == "transaction":
        return parse_transaction(file, file_name)
    return parse_attendance_summary(file, file_name)


def parse_transaction(file: BinaryIO, file_name: str | None = None) -> Records:
    df = _read_table(file, file_name)
    column_map = {_clean_column(col): col for col in df.columns}
    full_name_column = column_map.get("full name")
    first_name_column = column_map.get("first name")
    last_name_column = column_map.get("last name")
    records: Records = defaultdict(lambda: defaultdict(list))

    for _, row in df.iterrows():
        name = _row_employee_name(row, full_name_column, first_name_column, last_name_column)
        mark_date = normalize_date(row.get(column_map.get("date")))
        mark_times = split_times(row.get(column_map.get("time")))

        if not name or not mark_date or not mark_times:
            continue
        records[name][mark_date].extend(mark_times)

    return _regular_dict(records)


def parse_attendance_summary(file: BinaryIO, file_name: str | None = None) -> Records:
    df = _read_table(file, file_name)
    column_map = {_clean_column(col): col for col in df.columns}
    type_column = column_map.get("type")
    first_name_column = column_map.get("first name")
    last_name_column = column_map.get("last name")
    full_name_column = column_map.get("full name")

    if not type_column:
        raise ValueError("No se encontró la columna Type en el Attendance Summary.")

    date_columns = [col for col in df.columns if normalize_date(col)]
    records_by_source: dict[str, Records] = {
        "clock time": defaultdict(lambda: defaultdict(list)),
        "timetable 1 attendance records": defaultdict(lambda: defaultdict(list)),
    }

    current_name = ""
    for _, row in df.iterrows():
        row_type = str(row.get(type_column, "")).strip().lower()
        row_name = _row_employee_name(row, full_name_column, first_name_column, last_name_column)
        if row_name:
            current_name = row_name

        if row_type in IGNORED_SUMMARY_ROWS or row_type not in SUMMARY_MARK_ROWS or not current_name:
            continue

        for col in date_columns:
            mark_date = normalize_date(col)
            marks = split_times(row.get(col))
            if mark_date and marks:
                records_by_source[row_type][current_name][mark_date].extend(marks)

    clock_records = _regular_dict(records_by_source["clock time"])
    attendance_records = _regular_dict(records_by_source["timetable 1 attendance records"])
    return _merge_with_clock_priority(clock_records, attendance_records)


def read_employee_ids_from_template(template_file: BinaryIO | None) -> dict[str, str]:
    if template_file is None:
        return {}

    workbook = load_workbook(template_file, read_only=True, data_only=True)
    employee_ids: dict[str, str] = {}
    pattern = re.compile(r"ID:\s*(.*?)\s*-\s*(.+)", re.IGNORECASE)

    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            for value in row:
                if not value:
                    continue
                match = pattern.search(str(value))
                if match:
                    employee_id = match.group(1).strip()
                    employee_name = normalize_name(match.group(2))
                    employee_ids[name_key(employee_name)] = employee_id

    return employee_ids


def read_employee_ids_from_attendance(file: BinaryIO, file_name: str | None = None) -> dict[str, str]:
    df = _read_table(file, file_name)
    column_map = {_clean_column(col): col for col in df.columns}
    id_column = column_map.get("id")
    if not id_column:
        return {}

    full_name_column = column_map.get("full name")
    first_name_column = column_map.get("first name")
    last_name_column = column_map.get("last name")
    employee_ids: dict[str, str] = {}

    for _, row in df.iterrows():
        name = _row_employee_name(row, full_name_column, first_name_column, last_name_column)
        employee_id = _normalize_id(row.get(id_column))
        if name and employee_id is not None:
            employee_ids[name_key(name)] = employee_id

    return employee_ids


def _read_table(file: BinaryIO, file_name: str | None = None) -> pd.DataFrame:
    suffix = Path(file_name or "").suffix.lower()
    if suffix == ".csv":
        raw = pd.read_csv(file, header=None)
    else:
        raw = pd.read_excel(file, header=None)
    return _promote_detected_header(raw)


def _clean_column(value: object) -> str:
    return " ".join(str(value).strip().lower().split())


def _normalize_id(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None

    text = str(value).strip()
    if not text or text.lower() in ABSENT_VALUES:
        return None

    try:
        number = float(text)
    except ValueError:
        return text

    if number.is_integer():
        return str(int(number))
    return text


def _promote_detected_header(raw: pd.DataFrame) -> pd.DataFrame:
    header_row = _find_header_row(raw)
    if header_row is None:
        return pd.DataFrame()

    headers = [_normalize_header_cell(value, index) for index, value in enumerate(raw.iloc[header_row])]
    data = raw.iloc[header_row + 1 :].copy()
    data.columns = headers
    data = data.dropna(how="all")
    return data.reset_index(drop=True)


def _find_header_row(raw: pd.DataFrame) -> int | None:
    for index, row in raw.head(40).iterrows():
        values = {_clean_column(value) for value in row if pd.notna(value)}
        has_name = "full name" in values or {"first name", "last name"}.issubset(values)
        has_transaction_columns = has_name and {"date", "time"}.issubset(values)
        has_summary_columns = "type" in values and has_name

        if has_transaction_columns or has_summary_columns:
            return int(index)
    return None


def _normalize_header_cell(value: object, index: int) -> object:
    if pd.isna(value) or str(value).strip() == "":
        return f"Unnamed: {index}"
    return value


def _row_employee_name(row: pd.Series, full_name_col: object, first_name_col: object, last_name_col: object) -> str:
    if full_name_col and normalize_name(row.get(full_name_col)):
        return normalize_name(row.get(full_name_col))

    first = normalize_name(row.get(first_name_col)) if first_name_col else ""
    last = normalize_name(row.get(last_name_col)) if last_name_col else ""
    return normalize_name(f"{first} {last}")


def _merge_with_clock_priority(clock_records: Records, attendance_records: Records) -> Records:
    merged: Records = defaultdict(dict)
    all_names = list(dict.fromkeys([*attendance_records.keys(), *clock_records.keys()]))

    for name in all_names:
        all_dates = set(attendance_records.get(name, {})) | set(clock_records.get(name, {}))
        for mark_date in all_dates:
            marks = clock_records.get(name, {}).get(mark_date) or attendance_records.get(name, {}).get(mark_date, [])
            if marks:
                merged[name][mark_date] = marks

    return _regular_dict(merged)


def _regular_dict(records: Records) -> Records:
    return {name: dict(dates) for name, dates in records.items()}
