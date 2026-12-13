"""ETL COMPLETO de MJ GameStore (Fase 3): une los pasos 2 a 5 en un solo pipeline.

  1. Nulos       -> mediana en calificacion_usuario (+ marca 'califico')
  2. Outliers    -> detección con IQR (se informan, NO se eliminan)
  3. Codificación-> One-Hot de país y género preferido; canasta True/False para Apriori
  4. Escalado    -> StandardScaler en las variables numéricas

Salidas (carpeta backend/ml/salida/):
  - usuarios_procesados.csv : tabla por usuario lista para K-Means
  - canasta_apriori.csv     : compras x videojuegos (True/False) lista para Apriori

Los modelos de la Fase 4 usarán estas funciones:
    from etl import preparar_usuarios, preparar_canasta

Ejecutar desde la carpeta backend (con el venv activo):
    python ml/etl.py
"""
from pathlib import Path

import pandas as pd
from sklearn.preprocessing import StandardScaler

from datos import cargar_todas

SALIDA = Path(__file__).resolve().parent / "salida"
NUMERICAS = ["edad", "num_compras", "gasto_total", "horas_promedio", "clics_promedio", "calificacion_promedio"]


def imputar_nulos(interacciones):
    """Paso 2: rellena calificacion_usuario con la mediana y deja una marca de quién sí calificó."""
    df = interacciones.copy()
    df["califico"] = df["calificacion_usuario"].notna().astype(int)
    df["calificacion_usuario"] = df["calificacion_usuario"].fillna(df["calificacion_usuario"].median())
    return df


def detectar_outliers(serie):
    """Paso 3: devuelve los valores fuera de [Q1 - 1.5*IQR, Q3 + 1.5*IQR]."""
    q1, q3 = serie.quantile(0.25), serie.quantile(0.75)
    iqr = q3 - q1
    return serie[(serie < q1 - 1.5 * iqr) | (serie > q3 + 1.5 * iqr)]


def preparar_usuarios():
    """Pasos 2, 4 y 5. Devuelve (tabla_sin_escalar, tabla_lista_para_modelo)."""
    t = cargar_todas()

    # --- una fila por usuario con sus características
    compras = t["compras"].groupby("id_usuario").agg(
        num_compras=("id_compra", "count"), gasto_total=("total_pagado", "sum"))
    inter = imputar_nulos(t["interacciones_navegacion"]).groupby("id_usuario").agg(
        horas_promedio=("horas_jugadas", "mean"),
        clics_promedio=("clics_pagina", "mean"),
        calificacion_promedio=("calificacion_usuario", "mean"))

    datos = (t["usuarios"][["id_usuario", "edad", "pais", "genero_preferido"]]
             .merge(compras, on="id_usuario", how="left")
             .merge(inter, on="id_usuario", how="left"))
    datos[["num_compras", "gasto_total"]] = datos[["num_compras", "gasto_total"]].fillna(0)
    for col in ["horas_promedio", "clics_promedio", "calificacion_promedio"]:
        datos[col] = datos[col].fillna(datos[col].median())

    # --- One-Hot (paso 4)
    modelo = pd.get_dummies(datos, columns=["pais", "genero_preferido"], dtype=int)

    # --- Escalado (paso 5): solo las numéricas; las 0/1 se dejan igual
    modelo[NUMERICAS] = StandardScaler().fit_transform(modelo[NUMERICAS])
    return datos, modelo


def preparar_canasta():
    """Paso 4 (Apriori): una fila por compra, una columna por videojuego, True/False."""
    detalle = cargar_todas()["detalle_compras"]
    return pd.crosstab(detalle["id_compra"], detalle["id_juego"]).clip(upper=1).astype(bool)


if __name__ == "__main__":
    t = cargar_todas()
    print("=== ETL MJ GAMESTORE ===")
    print(f"Registros en la base: {sum(len(df) for df in t.values())}")

    nulos_antes = int(t["interacciones_navegacion"]["calificacion_usuario"].isna().sum())
    nulos_despues = int(imputar_nulos(t["interacciones_navegacion"])["calificacion_usuario"].isna().sum())
    print(f"1. Nulos imputados (calificacion_usuario): {nulos_antes} -> {nulos_despues}")

    print("2. Outliers detectados (IQR, no se eliminan):")
    for tabla, col in [("usuarios", "edad"), ("compras", "total_pagado"), ("detalle_compras", "precio_unitario"),
                       ("interacciones_navegacion", "horas_jugadas"), ("interacciones_navegacion", "clics_pagina")]:
        print(f"   {tabla}.{col}: {len(detectar_outliers(t[tabla][col]))}")

    sin_escalar, modelo = preparar_usuarios()
    canasta = preparar_canasta()
    print(f"3. Usuarios codificados: {modelo.shape[0]} filas x {modelo.shape[1]} columnas")
    print(f"   Canasta Apriori: {canasta.shape[0]} compras x {canasta.shape[1]} videojuegos")
    print(f"4. Variables escaladas: {', '.join(NUMERICAS)}")
    print(f"   Media tras escalar (debe ser ~0): {modelo[NUMERICAS].mean().abs().max():.6f}")

    SALIDA.mkdir(exist_ok=True)
    modelo.to_csv(SALIDA / "usuarios_procesados.csv", index=False)
    canasta.to_csv(SALIDA / "canasta_apriori.csv")
    print(f"\nArchivos guardados en: {SALIDA}")