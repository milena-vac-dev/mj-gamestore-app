"""Acceso a los datos para el análisis (ETL y modelos).

Lee las tablas directamente de MySQL usando la misma conexión del sistema (database.py),
así los modelos trabajan sobre la base de datos real y no sobre copias.
"""
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

# Permite importar database.py (carpeta backend) aunque el script se ejecute desde otra carpeta
sys.path.append(str(Path(__file__).resolve().parent.parent))
from database import get_connection  # noqa: E402

TABLAS = [
    "usuarios",
    "generos",
    "videojuegos",
    "compras",
    "detalle_compras",
    "interacciones_navegacion",
]


def cargar_tabla(nombre):
    """Devuelve una tabla de MySQL como DataFrame (tabla de pandas)."""
    if nombre not in TABLAS:
        raise ValueError(f"Tabla desconocida: {nombre}")
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {nombre}")
            df = pd.DataFrame(cur.fetchall())
    finally:
        conn.close()
    # MySQL entrega los DECIMAL (precios, totales, horas) como Decimal: se pasan a número normal (float)
    for col in df.columns:
        if df[col].map(lambda v: isinstance(v, Decimal)).any():
            df[col] = df[col].astype(float)
    return df


def cargar_todas():
    """Devuelve un diccionario {nombre_tabla: DataFrame} con las 6 tablas."""
    return {nombre: cargar_tabla(nombre) for nombre in TABLAS}