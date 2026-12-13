"""PASO 5 del ETL: ESCALADO de variables numéricas.

K-Means agrupa por DISTANCIA. Si una variable tiene números grandes (horas jugadas: 0-239)
y otra pequeños (edad: 15-38), la grande domina y la otra casi no cuenta.
Escalar pone todas en una escala comparable.

Decisión: StandardScaler (cada variable queda con media 0 y desviación 1).
  - Se prefiere sobre MinMaxScaler porque conservamos las compras de alto gasto
    (paso 3) y MinMaxScaler se deforma con los valores extremos.
Apriori NO necesita escalado (trabaja con True/False).

Primero se arma la tabla de características por usuario (1 fila = 1 usuario).
NO modifica la base de datos.

Ejecutar desde la carpeta backend (con el venv activo):
    python ml/05_escalar.py
"""
import pandas as pd
from sklearn.preprocessing import StandardScaler

from datos import cargar_todas

pd.set_option("display.width", 150)
pd.set_option("display.max_columns", 40)

t = cargar_todas()

# ---------------------------------------------------------------- 1. Tabla por usuario
usuarios = t["usuarios"][["id_usuario", "edad"]].copy()

compras = t["compras"].groupby("id_usuario").agg(
    num_compras=("id_compra", "count"),
    gasto_total=("total_pagado", "sum"),
)

inter = t["interacciones_navegacion"].copy()
inter["calificacion_usuario"] = inter["calificacion_usuario"].fillna(inter["calificacion_usuario"].median())  # paso 2
inter = inter.groupby("id_usuario").agg(
    horas_promedio=("horas_jugadas", "mean"),
    clics_promedio=("clics_pagina", "mean"),
    calificacion_promedio=("calificacion_usuario", "mean"),
)

datos = usuarios.merge(compras, on="id_usuario", how="left").merge(inter, on="id_usuario", how="left")

# Usuarios sin compras -> 0 compras y 0 gasto (es un dato real, no un vacío)
datos[["num_compras", "gasto_total"]] = datos[["num_compras", "gasto_total"]].fillna(0)

sin_inter = datos["horas_promedio"].isna().sum()
print(f"Usuarios: {len(datos)} | sin interacciones: {sin_inter}")
# Sin interacciones -> se imputa con la mediana de cada columna (igual criterio del paso 2)
for col in ["horas_promedio", "clics_promedio", "calificacion_promedio"]:
    datos[col] = datos[col].fillna(datos[col].median())

NUMERICAS = ["edad", "num_compras", "gasto_total", "horas_promedio", "clics_promedio", "calificacion_promedio"]

# ---------------------------------------------------------------- 2. Antes del escalado
print("\n=== ANTES (escalas muy distintas) ===")
print(datos[NUMERICAS].describe().loc[["mean", "std", "min", "max"]].round(2))

# ---------------------------------------------------------------- 3. Escalado
escalador = StandardScaler()
escalado = pd.DataFrame(escalador.fit_transform(datos[NUMERICAS]), columns=NUMERICAS)

print("\n=== DESPUÉS (media ~0, desviación ~1) ===")
print(escalado.describe().loc[["mean", "std", "min", "max"]].round(2))