"""PASO 1 del ETL: EXPLORAR los datos.

Solo mira y describe; NO modifica nada (ni la base de datos ni los datos).
Sirve para decidir, con evidencia, cómo limpiar y transformar en los pasos siguientes.

Ejecutar desde la carpeta backend (con el venv activo):
    python ml/01_explorar.py
"""
import pandas as pd

from datos import cargar_todas

pd.set_option("display.width", 150)
pd.set_option("display.max_columns", 30)

tablas = cargar_todas()

# ---------------------------------------------------------------- 1. Cuántos registros hay
print("=== 1. REGISTROS POR TABLA ===")
total = 0
for nombre, df in tablas.items():
    print(f"{nombre:26s} {len(df):5d} filas | {df.shape[1]} columnas")
    total += len(df)
print(f"{'TOTAL':26s} {total:5d}")

# ---------------------------------------------------------------- 2. Valores nulos (vacíos)
print("\n=== 2. VALORES NULOS ===")
hay_nulos = False
for nombre, df in tablas.items():
    nulos = df.isna().sum()
    for columna, cantidad in nulos[nulos > 0].items():
        hay_nulos = True
        print(f"{nombre}.{columna}: {cantidad} nulos ({cantidad / len(df):.1%} de la tabla)")
if not hay_nulos:
    print("No hay valores nulos")

# ---------------------------------------------------------------- 3. Variables numéricas
NUMERICAS = {
    "usuarios": ["edad"],
    "videojuegos": ["precio", "descuento_porcentaje", "calificacion_promedio"],
    "compras": ["total_pagado"],
    "detalle_compras": ["precio_unitario"],
    "interacciones_navegacion": ["horas_jugadas", "calificacion_usuario", "clics_pagina"],
}
print("\n=== 3. VARIABLES NUMÉRICAS (resumen) ===")
for nombre, columnas in NUMERICAS.items():
    print(f"\n-- {nombre}")
    resumen = tablas[nombre][columnas].describe().loc[["count", "mean", "std", "min", "50%", "max"]]
    print(resumen.round(2))

# ---------------------------------------------------------------- 4. Variables categóricas
CATEGORICAS = {
    "usuarios": ["pais", "genero_preferido"],
    "videojuegos": ["modo_juego"],
    "compras": ["metodo_pago"],
    "interacciones_navegacion": ["en_lista_deseos"],
}
print("\n=== 4. VARIABLES CATEGÓRICAS (cuántas veces aparece cada valor) ===")
for nombre, columnas in CATEGORICAS.items():
    for columna in columnas:
        print(f"\n-- {nombre}.{columna}")
        print(tablas[nombre][columna].value_counts().to_string())

# ---------------------------------------------------------------- 5. Rango de fechas
print("\n=== 5. RANGO DE FECHAS ===")
for nombre, columna in [("usuarios", "fecha_registro"), ("compras", "fecha_compra"),
                        ("interacciones_navegacion", "fecha_interaccion")]:
    fechas = pd.to_datetime(tablas[nombre][columna])
    print(f"{nombre}.{columna}: de {fechas.min():%Y-%m-%d} a {fechas.max():%Y-%m-%d}")