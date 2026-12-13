"""
MODELO DE MINERÍA DE DATOS: REGLAS DE ASOCIACIÓN (APRIORI) - MJ GAMESTORE
Fase 4:
- Validación Train/Test (80% entrenamiento / 20% prueba) sobre las compras.
- Optimización de hiperparámetros (grilla adaptada de min_support y min_confidence).
- Evaluación técnica con Soporte, Confianza, Lift (>1), Leverage y Convicción.
- Traducción a nombres reales de videojuegos y recomendaciones accionables.
"""

import json
import sys
from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split
from mlxtend.frequent_patterns import apriori, association_rules

ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.append(str(ML_DIR))

from datos import cargar_todas
from etl import preparar_canasta

SALIDA = ML_DIR / "salida"


def obtener_mapa_juegos(tablas: dict) -> dict[int, str]:
    """Busca la tabla de videojuegos en MySQL y devuelve {id_juego: nombre_juego}."""
    for nombre_tabla, df in tablas.items():
        if nombre_tabla in ("detalle_compras", "interacciones_navegacion"):
            continue
        col_id = "id_juego" if "id_juego" in df.columns else ("id" if "id" in df.columns and "juego" in nombre_tabla else None)
        if col_id:
            for col_nombre in ("titulo", "nombre", "nombre_juego", "title"):
                if col_nombre in df.columns:
                    return dict(zip(df[col_id], df[col_nombre]))
    return {}


def calcular_metricas_test(canasta_test: pd.DataFrame, ant_ids: list[int], con_ids: list[int]) -> dict:
    """Evalúa Soporte, Confianza y Lift de una regla sobre el conjunto de prueba (Test)."""
    if len(canasta_test) == 0:
        return {"soporte_test": 0.0, "confianza_test": 0.0, "lift_test": 0.0}

    tiene_ant = canasta_test[ant_ids].all(axis=1)
    tiene_con = canasta_test[con_ids].all(axis=1)
    tiene_ambos = tiene_ant & tiene_con

    sup_ant = tiene_ant.mean()
    sup_con = tiene_con.mean()
    sup_ambos = tiene_ambos.mean()

    conf_test = (sup_ambos / sup_ant) if sup_ant > 0 else 0.0
    lift_test = (conf_test / sup_con) if sup_con > 0 else 0.0

    return {
        "soporte_test": round(float(sup_ambos), 4),
        "confianza_test": round(float(conf_test), 4),
        "lift_test": round(float(lift_test), 4),
    }


def optimizar_hiperparametros(canasta_train: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """
    Prueba combinaciones de min_support y min_confidence adaptadas a 167 compras y 31 juegos.
    Elige la combinación que maximiza el Lift promedio manteniendo un número interpretable de reglas.
    """
    # Con 167 compras en train: 0.011 = al menos 2 compras juntas; 0.018 = al menos 3 compras juntas
    soportes = [0.006, 0.01, 0.012, 0.015, 0.018, 0.025]
    confianzas = [0.15, 0.20, 0.25, 0.35, 0.45]

    historial = []
    mejor_config = None
    mejor_score = -1.0

    for sup in soportes:
        itemsets = apriori(canasta_train, min_support=sup, use_colnames=True)
        if itemsets.empty:
            continue

        for conf in confianzas:
            reglas = association_rules(itemsets, metric="confidence", min_threshold=conf)
            reglas_positivas = reglas[reglas["lift"] > 1.0].copy()
            num_reglas = len(reglas_positivas)

            if num_reglas == 0:
                continue

            lift_prom = float(reglas_positivas["lift"].mean())
            conf_prom = float(reglas_positivas["confidence"].mean())

            historial.append({
                "min_support": sup,
                "min_confidence": conf,
                "reglas_encontradas": num_reglas,
                "lift_promedio": round(lift_prom, 4),
                "confianza_promedio": round(conf_prom, 4),
            })

            # Preferimos soportes que ocurran al menos 2 veces (>= 0.01) y entre 5 y 40 reglas
            factor_cantidad = 1.0 if 5 <= num_reglas <= 40 else 0.7
            factor_soporte = 1.15 if sup >= 0.01 else 0.85
            score = lift_prom * factor_cantidad * factor_soporte

            if score > mejor_score:
                mejor_score = score
                mejor_config = {
                    "min_support": sup,
                    "min_confidence": conf,
                    "reglas_encontradas": num_reglas,
                    "lift_promedio": round(lift_prom, 4),
                    "confianza_promedio": round(conf_prom, 4),
                }

    return mejor_config, pd.DataFrame(historial)


def entrenar_y_evaluar_apriori() -> dict:
    """Ejecuta todo el flujo de entrenamiento, validación y generación de resultados."""
    tablas = cargar_todas()
    mapa_juegos = obtener_mapa_juegos(tablas)
    canasta = preparar_canasta()

    # Diagnóstico de tamaño de canasta
    juegos_por_compra = canasta.sum(axis=1)
    compras_multiples = int((juegos_por_compra >= 2).sum())

    # 1. Validación: partición 80% entrenamiento / 20% prueba
    canasta_train, canasta_test = train_test_split(
        canasta, test_size=0.20, random_state=42
    )

    # 2. Optimización de hiperparámetros en Train
    mejor_config, tabla_grid = optimizar_hiperparametros(canasta_train)

    if mejor_config is None:
        raise ValueError(
            f"No se encontraron reglas. Compras con >=2 juegos: {compras_multiples} de {len(canasta)}."
        )

    # 3. Entrenamiento con los hiperparámetros óptimos
    itemsets_opt = apriori(
        canasta_train, min_support=mejor_config["min_support"], use_colnames=True
    )
    reglas = association_rules(
        itemsets_opt, metric="confidence", min_threshold=mejor_config["min_confidence"]
    )
    reglas = reglas[reglas["lift"] > 1.0].sort_values(
        by=["lift", "confidence"], ascending=False
    )

    # 4. Estructurar reglas interpretables y validarlas en Test
    reglas_formateadas = []
    for _, fila in reglas.iterrows():
        ant_ids = sorted(list(fila["antecedents"]))
        con_ids = sorted(list(fila["consequents"]))

        ant_nombres = [mapa_juegos.get(j, f"Juego #{j}") for j in ant_ids]
        con_nombres = [mapa_juegos.get(j, f"Juego #{j}") for j in con_ids]

        metricas_test = calcular_metricas_test(canasta_test, ant_ids, con_ids)

        lift_val = round(float(fila["lift"]), 4)
        conf_pct = round(float(fila["confidence"]) * 100, 1)

        if lift_val >= 2.5:
            accion = f"Crear Bundle VIP (-15%): {' + '.join(ant_nombres)} con {' + '.join(con_nombres)}"
        elif lift_val >= 1.5:
            accion = f"Recomendar en carrito ({conf_pct}% prob.): sugerir {', '.join(con_nombres)}"
        else:
            accion = f"Mostrar en 'También te puede gustar': {', '.join(con_nombres)}"

        reglas_formateadas.append({
            "antecedentes_ids": [int(x) for x in ant_ids],
            "consecuentes_ids": [int(x) for x in con_ids],
            "antecedentes": ant_nombres,
            "consecuentes": con_nombres,
            "soporte_train": round(float(fila["support"]), 4),
            "confianza_train": round(float(fila["confidence"]), 4),
            "lift_train": lift_val,
            "leverage": round(float(fila["leverage"]), 4),
            "conviccion": round(float(fila["conviction"]), 4) if pd.notna(fila["conviction"]) else None,
            **metricas_test,
            "accion_recomendada": accion,
        })

    frecuencia_juegos = (
        canasta.mean()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
    )
    top_juegos = [
        {
            "id_juego": int(row["id_juego"]),
            "nombre": mapa_juegos.get(int(row["id_juego"]), f"Juego #{int(row['id_juego'])}"),
            "soporte": round(float(row[0]), 4),
            "porcentaje_compras": round(float(row[0]) * 100, 1),
        }
        for _, row in frecuencia_juegos.iterrows()
    ]

    reglas_validadas_test = sum(1 for r in reglas_formateadas if r["lift_test"] > 1.0)

    resultado = {
        "modelo": "Apriori (Reglas de Asociación)",
        "dataset": {
            "total_compras": int(len(canasta)),
            "compras_con_multiples_juegos": compras_multiples,
            "promedio_juegos_por_compra": round(float(juegos_por_compra.mean()), 2),
            "compras_train": int(len(canasta_train)),
            "compras_test": int(len(canasta_test)),
            "total_videojuegos": int(canasta.shape[1]),
        },
        "hiperparametros_optimos": mejor_config,
        "busqueda_hiperparametros": tabla_grid.to_dict(orient="records"),
        "resumen_metricas": {
            "total_reglas": len(reglas_formateadas),
            "lift_maximo": max((r["lift_train"] for r in reglas_formateadas), default=0),
            "lift_promedio": mejor_config["lift_promedio"],
            "confianza_promedio": mejor_config["confianza_promedio"],
            "reglas_confirmadas_en_test": reglas_validadas_test,
        },
        "top_juegos_frecuentes": top_juegos,
        "reglas": reglas_formateadas,
    }

    SALIDA.mkdir(exist_ok=True)
    with open(SALIDA / "resultados_apriori.json", "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

    return resultado


if __name__ == "__main__":
    res = entrenar_y_evaluar_apriori()
    print("=== MODELO APRIORI - MJ GAMESTORE ===")
    print(f"Compras analizadas: {res['dataset']['total_compras']} "
          f"(Multi-juego: {res['dataset']['compras_con_multiples_juegos']} | "
          f"Promedio juegos/compra: {res['dataset']['promedio_juegos_por_compra']})")
    print(f"Partición: Train={res['dataset']['compras_train']} | Test={res['dataset']['compras_test']}")
    print(f"Hiperparámetros óptimos: min_support={res['hiperparametros_optimos']['min_support']}, "
          f"min_confidence={res['hiperparametros_optimos']['min_confidence']}")
    print(f"Reglas encontradas (Lift > 1): {res['resumen_metricas']['total_reglas']} "
          f"| Confirmadas en Test (Lift_test > 1): {res['resumen_metricas']['reglas_confirmadas_en_test']}")
    print(f"Lift máximo: {res['resumen_metricas']['lift_maximo']} | "
          f"Lift promedio: {res['resumen_metricas']['lift_promedio']}\n")

    print("--- TOP 5 REGLAS DE ASOCIACIÓN ---")
    for i, r in enumerate(res["reglas"][:5], 1):
        print(f"{i}. {', '.join(r['antecedentes'])}  ==>  {', '.join(r['consecuentes'])}")
        print(f"   Soporte: {r['soporte_train']:.2%} | Confianza: {r['confianza_train']:.2%} | "
              f"Lift Train: {r['lift_train']} | Lift Test: {r['lift_test']}")
        print(f"   Decisión: {r['accion_recomendada']}\n")