from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from src.exporter import build_output_workbook
from src.parser import (
    detect_file_type,
    parse_attendance_file,
    read_employee_ids_from_attendance,
    read_employee_ids_from_template,
)
from src.validator import build_validation_summary


st.set_page_config(page_title="Acomodo de marcas", page_icon="xlsx", layout="wide")

DEFAULT_TEMPLATE = Path(__file__).parent / "templates" / "template_marcas.xlsx"

st.title("Acomodo de marcas")

attendance_file = st.file_uploader(
    "Archivo de marcas",
    type=["xlsx", "xls", "csv"],
)

process = st.button("Procesar marcas", type="primary", disabled=not attendance_file)

if process:
    try:
        template_bytes = DEFAULT_TEMPLATE.read_bytes() if DEFAULT_TEMPLATE.exists() else None
        employee_ids = read_employee_ids_from_template(BytesIO(template_bytes)) if template_bytes else {}

        file_bytes = attendance_file.getvalue()
        file_name = attendance_file.name
        detected_type = detect_file_type(BytesIO(file_bytes), file_name)
        records = parse_attendance_file(BytesIO(file_bytes), file_name)
        source_employee_ids = read_employee_ids_from_attendance(BytesIO(file_bytes), file_name)
        employee_ids = {
            **employee_ids,
            **{key: value for key, value in source_employee_ids.items() if key not in employee_ids},
        }

        output_buffer, output_rows = build_output_workbook(
            records=records,
            employee_ids=employee_ids,
            template_file=BytesIO(template_bytes) if template_bytes else None,
        )
        summary = build_validation_summary(records, output_rows, employee_ids)

        st.success("Archivo procesado correctamente")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Tipo detectado", detected_type.replace("_", " ").title())
        c2.metric("Empleados", summary.employee_count)
        c3.metric("Fechas", summary.date_count)
        c4.metric("Filas generadas", summary.generated_rows)

        preview = pd.DataFrame(
            output_rows,
            columns=["", "Empleado / Fecha", "ENTRADA", "ALMUERZO", "ALMUERZO ", "SALIDA"],
        )
        st.dataframe(preview, use_container_width=True, hide_index=True)

        if summary.employees_without_id:
            st.warning("Empleados sin ID encontrado")
            st.write(summary.employees_without_id)

        if summary.single_mark_days:
            st.info("Días con solo una marca")
            st.write(summary.single_mark_days)

        if summary.two_mark_days:
            st.info("Días con dos marcas")
            st.write(summary.two_mark_days)

        st.download_button(
            "Descargar Excel final",
            data=output_buffer.getvalue(),
            file_name="marcas_formateadas.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    except Exception as exc:
        st.error("No se pudo procesar el archivo.")
        st.exception(exc)
