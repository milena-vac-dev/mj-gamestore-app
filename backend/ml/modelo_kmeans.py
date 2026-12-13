"""Modelo No Supervisado: Segmentación de Usuarios con K-Means (Fase 4).

Evalúa k = 2, 3, 4, 5 mediante Inercia (Método del Codo) y Coeficiente de Silueta,
entrena el modelo óptimo, etiqueta los clústeres con nombres de negocio y genera
alertas tempranas accionables conectadas directamente a MySQL.

Ejecutar prueba desde backend/:
    python ml/modelo_kmeans.py
"""
from pathlib import Path
import sys

# Asegura que Python encuentre etl.py y datos.py tanto si se ejecuta directo como desde FastAPI
ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from datos import cargar_todas
from etl import preparar_usuarios


def etiquetar_cluster(fila_centroide: pd.Series, media_gasto: float, media_horas: float) -> dict:
    """Asigna nombre de negocio, color y recomendación según los promedios reales del clúster."""
    gasto = fila_centroide["gasto_total"]
    horas = fila_centroide["horas_promedio"]
    compras = fila_centroide["num_compras"]

    if gasto >= media_gasto * 1.15 and compras >= 2:
        return {
            "nombre": "Compradores VIP",
            "descripcion": "Alto gasto acumulado y compras recurrentes en la tienda.",
            "accion": "Ofrecer acceso anticipado y bundles exclusivos sin descuento agresivo.",
            "color": "#8b5cf6",
        }
    elif horas >= media_horas:
        return {
            "nombre": "Jugadores Activos de Bajo Gasto",
            "descripcion": "Alta dedicación en horas jugadas, pero menor gasto frente al segmento VIP.",
            "accion": "Enviar cupones de descuento dirigidos en sus géneros favoritos.",
            "color": "#06b6d4",
        }
    else:
        return {
            "nombre": "Usuarios Casuales / En Riesgo",
            "descripcion": "Baja frecuencia de compra y menor tiempo de sesión registrado.",
            "accion": "Activar campañas de retención y recomendaciones personalizadas.",
            "color": "#f59e0b",
        }

def ejecutar_segmentacion(k_fijo: int | None = None) -> dict:
    """Entrena K-Means, evalúa k=2..5 y devuelve métricas, clústeres, alertas y usuarios."""
    datos_reales, datos_modelo = preparar_usuarios()
    tablas = cargar_todas()
    usuarios_info = tablas["usuarios"][["id_usuario", "nombre_usuario", "email"]]

    # Quitamos id_usuario para que el algoritmo no agrupe por número de ID
    X = datos_modelo.drop(columns=["id_usuario"])

    # 1. Evaluación técnica (Método del Codo + Coeficiente de Silueta para k = 2, 3, 4, 5)
    evaluacion_k = []
    mejor_k = 3
    mejor_silueta = -1.0

    for k in [2, 3, 4, 5]:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        etiquetas = km.fit_predict(X)
        silueta = float(silhouette_score(X, etiquetas))
        inercia = float(km.inertia_)

        evaluacion_k.append({
            "k": k,
            "inercia": round(inercia, 2),
            "silueta": round(silueta, 4),
        })

        # Priorizamos k >= 3 si mantiene buena cohesión para lograr una segmentación comercial rica
        if k >= 3 and silueta > mejor_silueta:
            mejor_silueta = silueta
            mejor_k = k

    k_elegido = k_fijo if k_fijo in [2, 3, 4, 5] else mejor_k

    # 2. Entrenamiento del modelo seleccionado
    modelo_final = KMeans(n_clusters=k_elegido, random_state=42, n_init=10)
    clusters_asignados = modelo_final.fit_predict(X)
    silueta_final = float(silhouette_score(X, clusters_asignados))
    inercia_final = float(modelo_final.inertia_)

    # 3. Interpretación de centroides con valores reales (sin escalar)
    df_resultado = datos_reales.copy()
    df_resultado["cluster"] = clusters_asignados
    df_resultado = df_resultado.merge(usuarios_info, on="id_usuario", how="left")

    resumen_numerico = df_resultado.groupby("cluster")[
        ["edad", "num_compras", "gasto_total", "horas_promedio", "clics_promedio", "calificacion_promedio"]
    ].mean()

    media_gasto_global = float(df_resultado["gasto_total"].mean())
    media_horas_global = float(df_resultado["horas_promedio"].mean())

    perfiles_cluster = {}
    nombres_usados = {}

    for cluster_id, fila in resumen_numerico.iterrows():
        meta = etiquetar_cluster(fila, media_gasto_global, media_horas_global)
        nombre_base = meta["nombre"]
        if nombre_base in nombres_usados:
            nombres_usados[nombre_base] += 1
            meta["nombre"] = f"{nombre_base} ({nombres_usados[nombre_base]})"
        else:
            nombres_usados[nombre_base] = 1

        cantidad = int((df_resultado["cluster"] == cluster_id).sum())
        perfiles_cluster[int(cluster_id)] = {
            "cluster_id": int(cluster_id),
            "nombre": meta["nombre"],
            "descripcion": meta["descripcion"],
            "accion": meta["accion"],
            "color": meta["color"],
            "total_usuarios": cantidad,
            "porcentaje": round((cantidad / len(df_resultado)) * 100, 1),
            "gasto_medio": round(float(fila["gasto_total"]), 2),
            "compras_promedio": round(float(fila["num_compras"]), 2),
            "horas_promedio": round(float(fila["horas_promedio"]), 1),
            "edad_promedio": round(float(fila["edad"]), 1),
            "calificacion_promedio": round(float(fila["calificacion_promedio"]), 2),
        }

    # 4. Alertas tempranas accionables para el Dashboard
    sin_compras_activos = df_resultado[
        (df_resultado["num_compras"] == 0) & (df_resultado["horas_promedio"] >= media_horas_global)
    ]
    en_riesgo_abandono = df_resultado[
        (df_resultado["num_compras"] <= 1) & (df_resultado["horas_promedio"] < media_horas_global * 0.6)
    ]
    top_vip = df_resultado[df_resultado["gasto_total"] >= media_gasto_global * 1.5]

    alertas = []
    if len(sin_compras_activos) > 0:
        alertas.append({
            "tipo": "oportunidad",
            "titulo": "Conversión pendiente de jugadores activos",
            "mensaje": f"{len(sin_compras_activos)} usuarios juegan más de {media_horas_global:.1f}h en promedio pero tienen 0 compras: enviar cupón de bienvenida del 15%.",
        })
    if len(en_riesgo_abandono) > 0:
        alertas.append({
            "tipo": "riesgo",
            "titulo": "Alerta temprana de abandono (Churn)",
            "mensaje": f"{len(en_riesgo_abandono)} usuarios muestran baja actividad y ≤1 compra: activar notificación de novedades en su género favorito.",
        })
    if len(top_vip) > 0:
        alertas.append({
            "tipo": "vip",
            "titulo": "Fidelización de segmento VIP",
            "mensaje": f"{len(top_vip)} usuarios superan en 50% el gasto medio (${media_gasto_global:.2f}): habilitar recompensas de lealtad.",
        })

    # 5. Lista de usuarios clasificados para gráficos de dispersión y tabla
    usuarios_clasificados = []
    for _, row in df_resultado.sort_values(by="gasto_total", ascending=False).iterrows():
        c_id = int(row["cluster"])
        usuarios_clasificados.append({
            "id_usuario": int(row["id_usuario"]),
            "nombre_usuario": row["nombre_usuario"],
            "email": row["email"],
            "pais": row["pais"],
            "genero_preferido": row["genero_preferido"],
            "edad": int(row["edad"]),
            "num_compras": int(row["num_compras"]),
            "gasto_total": round(float(row["gasto_total"]), 2),
            "horas_promedio": round(float(row["horas_promedio"]), 1),
            "clics_promedio": round(float(row["clics_promedio"]), 1),
            "cluster_id": c_id,
            "segmento": perfiles_cluster[c_id]["nombre"],
            "color": perfiles_cluster[c_id]["color"],
        })

    return {
        "algoritmo": "K-Means (No Supervisado)",
        "k_optimo": k_elegido,
        "coeficiente_silueta": round(silueta_final, 4),
        "inercia": round(inercia_final, 2),
        "total_usuarios": len(df_resultado),
        "evaluacion_k": evaluacion_k,
        "clusters": list(perfiles_cluster.values()),
        "alertas": alertas,
        "usuarios": usuarios_clasificados,
    }


if __name__ == "__main__":
    res = ejecutar_segmentacion()
    print("=== MODELO K-MEANS MJ GAMESTORE ===")
    print(f"k óptimo seleccionado : {res['k_optimo']}")
    print(f"Coeficiente de Silueta: {res['coeficiente_silueta']}")
    print(f"Inercia               : {res['inercia']}")
    print("\nEvaluación Método del Codo y Silueta:")
    for item in res["evaluacion_k"]:
        print(f"  k={item['k']} -> Inercia: {item['inercia']} | Silueta: {item['silueta']}")
    print("\nSegmentos identificados:")
    for c in res["clusters"]:
        print(f"  [{c['cluster_id']}] {c['nombre']}: {c['total_usuarios']} usuarios | Gasto medio: ${c['gasto_medio']} | Horas: {c['horas_promedio']}h")