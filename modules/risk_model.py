"""Risk Score 0–100: fórmula ponderada com poucos dados ou RandomForest com dados suficientes."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler

FEATURES = [
    "risco_fornecimento",
    "lead_time",
    "variabilidade_preco",
    "dependencia_fornecedor",
    "criticidade_operacional",
]

MIN_SAMPLES_RF = 24


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def model_path() -> Path:
    return _project_root() / "models" / "risk_model.pkl"


def weighted_risk_score(df: pd.DataFrame) -> np.ndarray:
    """Fórmula ponderada com features normalizadas, saída 0–100."""
    r = pd.to_numeric(df["risco_fornecimento"], errors="coerce").fillna(5.0)
    lt = pd.to_numeric(df["lead_time"], errors="coerce").fillna(10.0)
    vp = pd.to_numeric(df["variabilidade_preco"], errors="coerce").fillna(5.0)
    dep = pd.to_numeric(df["dependencia_fornecedor"], errors="coerce").fillna(5.0)
    crit = pd.to_numeric(df["criticidade_operacional"], errors="coerce").fillna(5.0)

    lt_scaled = (lt - lt.min()) / (lt.max() - lt.min() + 1e-9) * 10.0

    raw = 0.30 * r + 0.25 * lt_scaled + 0.15 * vp + 0.15 * dep + 0.15 * crit
    scaler = MinMaxScaler(feature_range=(0, 100))
    return scaler.fit_transform(raw.to_numpy().reshape(-1, 1)).ravel()


def train_rf(df: pd.DataFrame) -> Tuple[RandomForestRegressor, np.ndarray]:
    X = df[FEATURES].astype(float)
    y = weighted_risk_score(df)
    rf = RandomForestRegressor(
        n_estimators=220,
        max_depth=7,
        random_state=42,
        n_jobs=-1,
    )
    rf.fit(X, y)
    pred = np.clip(rf.predict(X), 0.0, 100.0)
    return rf, pred


def predict_risk(df: pd.DataFrame, rf: Optional[RandomForestRegressor]) -> np.ndarray:
    X = df[FEATURES].astype(float)
    if rf is None:
        return weighted_risk_score(df)
    return np.clip(rf.predict(X), 0.0, 100.0)


def save_bundle(rf: Optional[RandomForestRegressor]) -> None:
    path = model_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": rf, "features": FEATURES}, path)


def compute_risk_scores(df: pd.DataFrame, refit: bool = True) -> pd.DataFrame:
    """
    Calcula risk_score. Com amostras suficientes treina RandomForest; caso contrário fórmula.
    Persiste joblib quando refit=True.
    """
    out = df.copy()
    rf: Optional[RandomForestRegressor] = None

    if len(out) >= MIN_SAMPLES_RF:
        rf, scores = train_rf(out)
    else:
        scores = weighted_risk_score(out)

    out["risk_score"] = scores

    if refit:
        save_bundle(rf)

    return out
