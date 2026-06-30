from src.exporter import build_output_rows


def test_missing_employee_id_uses_zero_header():
    rows = build_output_rows({"Kattia Arias Gutiérrez": {"01-06-2026": ["07:22"]}}, {})

    assert rows[0] == ["", "ID: 0 - Kattia Arias Gutiérrez", "ENTRADA", "ALMUERZO", "ALMUERZO", "SALIDA"]


def test_zero_employee_id_is_not_treated_as_missing():
    rows = build_output_rows(
        {"Kattia Arias Gutiérrez": {"01-06-2026": ["07:22"]}},
        {"kattia arias gutierrez": "0"},
    )

    assert rows[0] == ["", "ID: 0 - Kattia Arias Gutiérrez", "ENTRADA", "ALMUERZO", "ALMUERZO", "SALIDA"]
