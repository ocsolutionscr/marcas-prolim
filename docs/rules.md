# Reglas de acomodo de marcas

## Prioridad de fuentes

1. Transaction.
2. Clock Time dentro de Attendance Summary.
3. Timetable 1 Attendance Records.

No se usa `Timetable 1 Check-In/Out Times` como fuente de marcas.

## Limpieza

- Fechas finales en formato `DD-MM-YYYY`.
- Horas finales en formato `HH:MM`.
- Marcas duplicadas o casi duplicadas dentro de 5 minutos se reducen a la primera.
- Días vacíos, `--`, `Absent` o `None` se omiten.

## Clasificación

- Ventanas horarias principales:
  - Entrada: `04:00` a `10:00`.
  - Almuerzo: `11:00` a `15:30`.
  - Salida: `16:00` a `23:00`.
- Primero se clasifican las marcas según su ventana horaria.
- Si una marca no cae en ninguna ventana, se usa el acomodo por posición como respaldo.
- 1 marca fuera de ventana: `ENTRADA`.
- 2 marcas fuera de ventana: primera `ENTRADA`; segunda `SALIDA` si es `>= 15:00`, si no `ALMUERZO`.
- 3 marcas fuera de ventana: primera `ENTRADA`; si la última es `>= 15:00`, segunda `ALMUERZO` y última `SALIDA`; si no, segunda y tercera son almuerzos.
- 4 o más marcas fuera de ventana: primera `ENTRADA`, segunda `ALMUERZO`, tercera `ALMUERZO`, última `SALIDA`.
- Nunca se inventan marcas faltantes.

## Formato visual

Solo las filas de título de empleado llevan fondo azul, texto blanco y negrita. Las filas de fechas se mantienen con fondo blanco, texto negro y sin negrita.
