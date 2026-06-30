# Attendance Marks Formatter

App Streamlit para convertir archivos de asistencia en un Excel estándar de marcas por empleado.

## Formato final

| Fecha | Entrada | Almuerzo | Almuerzo | Salida |
|---|---|---|---|---|
| 01-06-2026 | 07:22 | 13:58 | 14:57 | 17:00 |

## Reglas principales

- Soporta archivos `Transaction` y `Attendance Summary`.
- Agrupa las marcas por empleado y fecha.
- Usa `Clock Time` como fuente principal en `Attendance Summary` cuando existe.
- Elimina marcas duplicadas y casi duplicadas dentro de 5 minutos.
- Clasifica hasta cuatro columnas: entrada, salida a almuerzo, entrada de almuerzo y salida.
- Mantiene solo los encabezados de empleado con fondo azul, texto blanco y negrita.

## Instalación

```bash
pip install -r requirements.txt
```

## Ejecutar

```bash
streamlit run app.py
```

## Uso

1. Subir el archivo de marcas.
2. Presionar **Procesar marcas**.
3. Revisar el resumen y descargar el Excel final.

La app usa automáticamente el template interno `templates/template_marcas.xlsx`.
