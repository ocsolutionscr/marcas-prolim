from __future__ import annotations

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.worksheet import Worksheet


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True)
NORMAL_FILL = PatternFill("solid", fgColor="FFFFFF")
NORMAL_FONT = Font(color="000000", bold=False)
LATE_ENTRY_FILL = PatternFill("solid", fgColor="FFC7CE")
LATE_ENTRY_FONT = Font(color="9C0006", bold=False)
THIN_BORDER = Border(
    left=Side(style="thin", color="D9E2F3"),
    right=Side(style="thin", color="D9E2F3"),
    top=Side(style="thin", color="D9E2F3"),
    bottom=Side(style="thin", color="D9E2F3"),
)


def apply_output_format(sheet: Worksheet) -> None:
    widths = {"A": 4, "B": 34, "C": 12, "D": 12, "E": 12, "F": 12}
    for column, width in widths.items():
        sheet.column_dimensions[column].width = width

    for row in sheet.iter_rows(min_row=1, max_col=6):
        is_header = bool(row[1].value and str(row[1].value).startswith("ID:"))
        is_blank = not any(cell.value for cell in row)

        for cell in row:
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = THIN_BORDER if not is_blank else Border()
            if is_header:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            else:
                cell.fill = NORMAL_FILL
                cell.font = NORMAL_FONT

        entry_cell = row[2]
        if not is_header and _is_late_entry(entry_cell.value):
            entry_cell.fill = LATE_ENTRY_FILL
            entry_cell.font = LATE_ENTRY_FONT

        row[1].alignment = Alignment(horizontal="left", vertical="center")


def _is_late_entry(value: object) -> bool:
    if value is None:
        return False

    text = str(value).strip()
    return bool(text) and text > "07:35"
