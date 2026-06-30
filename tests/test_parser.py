from io import BytesIO

import pandas as pd

from src.parser import (
    normalize_date,
    parse_attendance_summary,
    parse_transaction,
    read_employee_ids_from_attendance,
)


def to_excel_buffer(df):
    buffer = BytesIO()
    df.to_excel(buffer, index=False)
    buffer.seek(0)
    return buffer


def test_transaction_groups_by_name_and_date():
    df = pd.DataFrame(
        [
            {"Full Name": "Jaime Reyes Calvo", "Date": "01-06-2026", "Time": "07:22"},
            {"Full Name": "Jaime Reyes Calvo", "Date": "01-06-2026", "Time": "17:00"},
        ]
    )

    records = parse_transaction(to_excel_buffer(df), "transaction.xlsx")

    assert records["Jaime Reyes Calvo"]["01-06-2026"] == ["07:22", "17:00"]


def test_transaction_detects_header_below_title_rows_and_first_last_name():
    df = pd.DataFrame(
        [
            ["Prolim CR", None, None, None],
            ["Transaction", None, None, None],
            ["Export Time: 30-06-2026 08:45", None, None, None],
            ["First Name", "Last Name", "Date", "Time"],
            ["Jaime", "Reyes Calvo", "01-06-2026", "07:22"],
            ["Jaime", "Reyes Calvo", "01-06-2026", "17:00"],
        ]
    )

    records = parse_transaction(to_excel_buffer(df), "transaction.xlsx")

    assert records["Jaime Reyes Calvo"]["01-06-2026"] == ["07:22", "17:00"]


def test_reads_zero_id_as_valid_employee_id():
    df = pd.DataFrame(
        [
            ["First Name", "Last Name", "ID", "Date", "Time"],
            ["Kattia", "Arias Gutiérrez", 0, "01-06-2026", "07:22"],
        ]
    )

    employee_ids = read_employee_ids_from_attendance(to_excel_buffer(df), "transaction.xlsx")

    assert employee_ids["kattia arias gutierrez"] == "0"


def test_attendance_summary_prefers_clock_time():
    df = pd.DataFrame(
        [
            {
                "ID": 10,
                "First Name": "Jaime",
                "Last Name": "Reyes Calvo",
                "Type": "Timetable 1 Attendance Records",
                "01-06-2026": "07:30/13:40/14:34",
            },
            {
                "ID": 10,
                "First Name": "Jaime",
                "Last Name": "Reyes Calvo",
                "Type": "Clock Time",
                "01-06-2026": "07:30 13:40 14:34 17:13",
            },
        ]
    )

    records = parse_attendance_summary(to_excel_buffer(df), "summary.xlsx")

    assert records["Jaime Reyes Calvo"]["01-06-2026"] == ["07:30", "13:40", "14:34", "17:13"]


def test_short_date_uses_current_year():
    assert normalize_date("15-05").startswith("15-05-")
