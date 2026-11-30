"""Entrena y evalúa todos los modelos del proyecto con la misma partición.

Ejecutar desde la carpeta proyecto-inmobiliario-main:
    python entrenar_modelos.py

Genera en la carpeta models/:
    random_forest.joblib            Random Forest único (6 variables)
    clasificador_segmento.joblib    Clasificador promedio / alto valor
    rf_promedio.joblib              Random Forest para viviendas promedio
    rf_alto_valor.joblib            Random Forest para viviendas de alto valor
    configuracion_dos_modelos.json  Umbrales y rangos de predicción
    metricas.csv                    Métricas en el conjunto de prueba (todas las viviendas)
    metricas_segmentos.csv          Métricas por segmento (todas / promedio / alto valor)
    histograma_error.csv            Distribución del error porcentual por modelo y segmento
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (accuracy_score, mean_absolute_error, mean_squared_error,
                             precision_score, r2_score, recall_score, roc_auc_score)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

RAIZ = Path(__file__).resolve().parent
DATOS = RAIZ / "data" / "processed"
MODELOS = RAIZ / "models"
MODELOS.mkdir(exist_ok=True)

X_COLS = ["Comuna", "Dorms", "Baths", "Built Area", "Total Area", "Parking"]
NUM_COLS = ["Dorms", "Baths", "Built Area", "Total Area", "Parking"]

UMBRAL_ALTO = 15_000       # UF: desde aquí una vivienda es "alto valor"
LIMITE_PROMEDIO = 25_000   # el modelo promedio se entrena con viviendas bajo este precio
LIMITE_ALTO = 10_000       # el modelo de alto valor se entrena con viviendas sobre este precio
PROB_CORTE = 0.8           # probabilidad mínima para usar el modelo de alto valor

NOMBRE_DOS = "Dos modelos (promedio + alto valor)"
NOMBRE_RF = "Random Forest único"
NOMBRE_SIMPLE = "Regresión lineal simple (sup. construida)"


def preprocesador():
    return ColumnTransformer([
        ("numericas", SimpleImputer(strategy="median"), NUM_COLS),
        ("categoricas", OneHotEncoder(handle_unknown="ignore"), ["Comuna"]),
    ])


def random_forest():
    return Pipeline([
        ("preprocesamiento", preprocesador()),
        ("modelo", RandomForestRegressor(n_estimators=100, min_samples_leaf=2, random_state=42, n_jobs=-1)),
    ])


def metricas(y, p):
    return {"MAE (UF)": mean_absolute_error(y, p),
            "RMSE (UF)": float(np.sqrt(mean_squared_error(y, p))),
            "MAPE (%)": float(np.mean(np.abs(y - p) / y) * 100),
            "R2": r2_score(y, p),
            "n": len(y)}


# 1. Datos: mismos archivos y mismos duplicados eliminados que el notebook 03
rm = pd.read_csv(DATOS / "precios_casas_rm_limpio.csv")
web = pd.read_csv(DATOS / "propiedades_web_scrape_limpio.csv")
datos = pd.concat([rm, web], ignore_index=True)
datos = datos.drop_duplicates(subset=["id"] + X_COLS + ["Price_UF"], keep="first")

X = datos[X_COLS]
y = datos["Price_UF"].to_numpy()
grupos = datos["id"].astype("string").copy()
sin_id = grupos.isna()
grupos.loc[sin_id] = [f"sin_id_{i}" for i in datos.index[sin_id]]

# 2. Partición 80/20 por id: una misma vivienda nunca queda en entrenamiento y prueba
idx_tr, idx_te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(X, y, groups=grupos))
Xtr, Xte, ytr, yte = X.iloc[idx_tr], X.iloc[idx_te], y[idx_tr], y[idx_te]
print(f"Viviendas: {len(datos)} | entrenamiento: {len(idx_tr)} | prueba: {len(idx_te)}")

# 3. Modelos de referencia
pred = {}
pred["Media de entrenamiento"] = np.full(len(yte), ytr.mean())
regresion_simple = Pipeline([("imputar", SimpleImputer(strategy="median")), ("modelo", LinearRegression())])
regresion_simple.fit(Xtr[["Built Area"]], ytr)
pred[NOMBRE_SIMPLE] = regresion_simple.predict(Xte[["Built Area"]])

# 4. Random Forest único
rf = random_forest().fit(Xtr, ytr)
pred[NOMBRE_RF] = rf.predict(Xte)

# 5. Dos modelos: clasificador de segmento + un Random Forest por segmento
clasificador = Pipeline([
    ("preprocesamiento", preprocesador()),
    ("modelo", RandomForestClassifier(n_estimators=200, min_samples_leaf=2, random_state=42,
                                      n_jobs=-1, class_weight="balanced")),
]).fit(Xtr, ytr >= UMBRAL_ALTO)
rf_promedio = random_forest().fit(Xtr[ytr < LIMITE_PROMEDIO], ytr[ytr < LIMITE_PROMEDIO])
rf_alto = random_forest().fit(Xtr[ytr >= LIMITE_ALTO], ytr[ytr >= LIMITE_ALTO])

prob = clasificador.predict_proba(Xte)[:, 1]
usa_alto = prob >= PROB_CORTE
pred[NOMBRE_DOS] = np.where(usa_alto, rf_alto.predict(Xte), rf_promedio.predict(Xte))

# 6. Métricas generales y por segmento
orden = ["Media de entrenamiento", NOMBRE_SIMPLE, NOMBRE_RF, NOMBRE_DOS]
alto_real = yte >= UMBRAL_ALTO
filas = []
for nombre in orden:
    for segmento, m in [("Todas", np.ones(len(yte), bool)), ("Promedio (< 15 mil UF)", ~alto_real),
                        ("Alto valor (≥ 15 mil UF)", alto_real)]:
        filas.append({"Modelo": nombre, "Segmento": segmento, **metricas(yte[m], pred[nombre][m])})
segmentos = pd.DataFrame(filas)
segmentos["Modelo_orden"] = segmentos["Modelo"].map({NOMBRE_DOS: 1, NOMBRE_RF: 2, NOMBRE_SIMPLE: 3, "Media de entrenamiento": 4})
segmentos.to_csv(MODELOS / "metricas_segmentos.csv", index=False)
segmentos[segmentos["Segmento"] == "Todas"][["Modelo", "MAE (UF)", "RMSE (UF)", "MAPE (%)", "R2", "n"]].to_csv(
    MODELOS / "metricas.csv", index=False)

# 7. Histograma del error porcentual (predicho vs real)
cortes = [-np.inf, -0.5, -0.3, -0.1, 0.1, 0.3, 0.5, np.inf]
etiquetas = ["< −50%", "−50 a −30%", "−30 a −10%", "−10 a +10%", "+10 a +30%", "+30 a +50%", "> +50%"]
hist = []
for nombre in [NOMBRE_SIMPLE, NOMBRE_RF, NOMBRE_DOS]:
    tramo = pd.cut((pred[nombre] - yte) / yte, cortes, labels=etiquetas)
    for segmento, m in [("Todas", np.ones(len(yte), bool)), ("Promedio (< 15 mil UF)", ~alto_real),
                        ("Alto valor (≥ 15 mil UF)", alto_real)]:
        frec = pd.Series(tramo[m]).value_counts(normalize=True)
        for i, e in enumerate(etiquetas):
            hist.append({"Modelo": nombre, "Segmento": segmento, "Tramo_error": e, "Tramo_orden": i,
                         "Porcentaje": float(frec.get(e, 0))})
pd.DataFrame(hist).to_csv(MODELOS / "histograma_error.csv", index=False)

# 8. Rango de predicción: cuantiles 10% y 90% del cociente real / predicho, por segmento usado
cociente = yte / pred[NOMBRE_DOS]
config = {
    "umbral_alto_uf": UMBRAL_ALTO, "limite_promedio_uf": LIMITE_PROMEDIO, "limite_alto_uf": LIMITE_ALTO,
    "prob_corte": PROB_CORTE, "n_prueba": int(len(yte)), "n_entrenamiento": int(len(ytr)),
    "version_sklearn": sklearn.__version__,
    "rango_promedio": [float(np.quantile(cociente[~usa_alto], 0.1)), float(np.quantile(cociente[~usa_alto], 0.9))],
    "rango_alto": [float(np.quantile(cociente[usa_alto], 0.1)), float(np.quantile(cociente[usa_alto], 0.9))],
    "clasificador": {"accuracy": accuracy_score(alto_real, usa_alto), "precision": precision_score(alto_real, usa_alto),
                     "recall": recall_score(alto_real, usa_alto), "roc_auc": roc_auc_score(alto_real, prob)},
}
(MODELOS / "configuracion_dos_modelos.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")

# 9. Guardar modelos
joblib.dump(rf, MODELOS / "random_forest.joblib", compress=3)
joblib.dump(clasificador, MODELOS / "clasificador_segmento.joblib", compress=3)
joblib.dump(rf_promedio, MODELOS / "rf_promedio.joblib", compress=3)
joblib.dump(rf_alto, MODELOS / "rf_alto_valor.joblib", compress=3)

print(segmentos.round(3).to_string(index=False))
print(json.dumps(config, indent=2, ensure_ascii=False))
print("LISTO")
