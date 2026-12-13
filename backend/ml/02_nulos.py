"""PASO 2 del ETL: MANEJO DE VALORES NULOS (imputación).

Único campo con nulos: interacciones_navegacion.calificacion_usuario
(el usuario interactuó con el juego pero no lo calificó).

Decisión: imputar con la MEDIANA y guardar una marca de "sí calificó / no calificó".
NO modifica la base de datos; trabaja sobre una copia en memoria.

Ejecutar desde la carpeta backend (con el venv activo):
    python ml/02_nulos.py
"""
from datos import cargar_tabla

df = cargar_tabla("interacciones_navegacion")
col = "calificacion_usuario"

# ---------------------------------------------------------------- 1. Situación antes
print("=== ANTES ===")
nulos = df[col].isna().sum()
print(f"Filas: {len(df)} | nulos en {col}: {nulos} ({nulos / len(df):.1%})")
print("Valores existentes:")
print(df[col].value_counts().sort_index().to_string())
print(f"Media: {df[col].mean():.3f} | Mediana: {df[col].median():.1f} | Desv. estándar: {df[col].std():.3f}")

# ---------------------------------------------------------------- 2. Imputación
mediana = df[col].median()

# Marca: 1 = el usuario SÍ calificó, 0 = no calificó (se calcula ANTES de rellenar)
df["califico"] = df[col].notna().astype(int)

df[col] = df[col].fillna(mediana)

# ---------------------------------------------------------------- 3. Verificación
print("\n=== DESPUÉS ===")
print(f"Nulos restantes en {col}: {df[col].isna().sum()}")
print(f"Media: {df[col].mean():.3f} | Mediana: {df[col].median():.1f} | Desv. estándar: {df[col].std():.3f}")
print("Valores:")
print(df[col].value_counts().sort_index().to_string())
print(f"\nMarca 'califico': {df['califico'].sum()} sí calificaron, {(df['califico'] == 0).sum()} no")
print(f"\nValor usado para imputar (mediana): {mediana}")