"""PASO 3 del ETL: DETECCIÓN DE VALORES ATÍPICOS (outliers).

Método: regla del rango intercuartílico (IQR).
    Q1 = valor bajo el cual está el 25% de los datos
    Q3 = valor bajo el cual está el 75% de los datos
    IQR = Q3 - Q1
    Un dato es atípico si es menor que  Q1 - 1.5*IQR  o mayor que  Q3 + 1.5*IQR

Este paso solo DETECTA y muestra; no borra ni cambia nada.
La decisión (qué hacer con cada caso) se toma viendo esta salida.

Ejecutar desde la carpeta backend (con el venv activo):
    python ml/03_outliers.py
"""
from datos import cargar_todas

tablas = cargar_todas()

# Variables numéricas que usarán los modelos (o que sirven para construirlas)
VARIABLES = [
    ("usuarios", "edad"),
    ("compras", "total_pagado"),
    ("detalle_compras", "precio_unitario"),
    ("interacciones_navegacion", "horas_jugadas"),
    ("interacciones_navegacion", "clics_pagina"),
]

print(f"{'variable':42s} {'Q1':>7s} {'Q3':>7s} {'límite inf':>11s} {'límite sup':>11s} {'atípicos':>9s}")
print("-" * 92)

detalle = {}
for tabla, col in VARIABLES:
    serie = tablas[tabla][col].dropna()
    q1, q3 = serie.quantile(0.25), serie.quantile(0.75)
    iqr = q3 - q1
    inf, sup = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    fuera = serie[(serie < inf) | (serie > sup)]
    print(f"{tabla + '.' + col:42s} {q1:7.2f} {q3:7.2f} {inf:11.2f} {sup:11.2f} {len(fuera):6d} ({len(fuera) / len(serie):.1%})")
    detalle[(tabla, col)] = fuera

print("\n=== DETALLE DE LOS ATÍPICOS (valores ordenados) ===")
for (tabla, col), fuera in detalle.items():
    if len(fuera):
        valores = sorted(fuera.round(2).tolist())
        print(f"\n{tabla}.{col}: {len(fuera)} casos")
        print("  ", valores[:15], "..." if len(valores) > 15 else "")