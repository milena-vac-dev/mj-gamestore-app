"""PASO 4 del ETL: CODIFICACIÓN de variables categóricas.

Los modelos solo entienden números, así que los textos se convierten:

  * One-Hot  -> para categorías SIN orden (país, género preferido).
                Cada valor pasa a ser una columna con 1 (sí) o 0 (no).
  * Ordinal  -> solo se usaría si las categorías tuvieran orden (ej. Bajo < Medio < Alto).
                Aquí ninguna variable de texto lo tiene, por eso no se aplica.
  * Canasta  -> para Apriori: una fila por compra y una columna por videojuego (True/False).
                Es también una codificación One-Hot, pero de "qué juegos van en cada compra".

NO modifica la base de datos; trabaja sobre copias en memoria.

Ejecutar desde la carpeta backend (con el venv activo):
    python ml/04_codificar.py
"""
import pandas as pd

from datos import cargar_todas

pd.set_option("display.width", 150)
pd.set_option("display.max_columns", 40)

tablas = cargar_todas()

# ---------------------------------------------------------------- 1. One-Hot de usuarios (para K-Means)
usuarios = tablas["usuarios"]
print("=== 1. ONE-HOT: usuarios (país y género preferido) ===")
print(f"Columnas antes: {usuarios.shape[1]}")

usuarios_cod = pd.get_dummies(usuarios, columns=["pais", "genero_preferido"], dtype=int)

nuevas = [c for c in usuarios_cod.columns if c.startswith(("pais_", "genero_preferido_"))]
print(f"Columnas después: {usuarios_cod.shape[1]}  ({len(nuevas)} columnas nuevas)")
print("Columnas creadas:")
for c in nuevas:
    print(f"  {c:40s} suma = {usuarios_cod[c].sum()}")

# Comprobación: cada usuario debe tener exactamente un 1 en país y uno en género
cols_pais = [c for c in nuevas if c.startswith("pais_")]
cols_gen = [c for c in nuevas if c.startswith("genero_preferido_")]
assert (usuarios_cod[cols_pais].sum(axis=1) == 1).all()
assert (usuarios_cod[cols_gen].sum(axis=1) == 1).all()
print("Verificación OK: cada usuario tiene un solo país y un solo género.")

# ---------------------------------------------------------------- 2. Canasta para Apriori
detalle = tablas["detalle_compras"]
canasta = pd.crosstab(detalle["id_compra"], detalle["id_juego"]).clip(upper=1).astype(bool)
print("\n=== 2. CANASTA PARA APRIORI (compras x videojuegos) ===")
print(f"Forma: {canasta.shape[0]} compras x {canasta.shape[1]} videojuegos")
print(f"Juegos por compra -> promedio: {canasta.sum(axis=1).mean():.2f} | máximo: {canasta.sum(axis=1).max()}")
una = (canasta.sum(axis=1) == 1).sum()
print(f"Compras con un solo juego (no sirven para reglas): {una} de {len(canasta)}")
print(f"Compras con 2 o más juegos (útiles para Apriori): {len(canasta) - una}")