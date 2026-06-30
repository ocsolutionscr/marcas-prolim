from openpyxl import Workbook

from src.formatter import apply_output_format


def test_late_entry_is_highlighted_after_735():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["", "ID: 1 - Persona", "ENTRADA", "ALMUERZO", "ALMUERZO", "SALIDA"])
    sheet.append(["", "01-06-2026", "07:36", "", "", ""])
    sheet.append(["", "02-06-2026", "07:35", "", "", ""])

    apply_output_format(sheet)

    assert sheet["C2"].fill.fgColor.rgb == "00FFC7CE"
    assert sheet["C3"].fill.fgColor.rgb == "00FFFFFF"
