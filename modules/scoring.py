"""Supplier Score 0–100 e classificação estratégica."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _normalize_lead_time(series: pd.Series) -> np.ndarray:
    lt = pd.to_numeric(series, errors="coerce").fillna(10.0).to_numpy(dtype=float)
    span = float(lt.max() - lt.min()) + 1e-9
    return (lt - lt.min()) / span * 9.0 + 1.0  # 1..10


def compute_supplier_scores(df: pd.DataFrame) -> pd.DataFrame:
    """
    supplier_score =
      (100 - risk_score) * 0.4
      + (impacto_financeiro / 5) * 100 * 0.3
      + (1 / lead_time_normalizado) * 100 * 0.3
    """
    out = df.copy()
    risk = pd.to_numeric(out["risk_score"], errors="coerce").fillna(50.0).clip(0, 100)
    impacto = pd.to_numeric(out["impacto_financeiro"], errors="coerce").fillna(5.0).clip(1, 10)
    lt_n = _normalize_lead_time(out["lead_time"])
    inv_lt = 1.0 / np.maximum(lt_n, 0.25)

    part_a = (100.0 - risk) * 0.4
    part_b = (impacto / 5.0) * 100.0 * 0.3
    part_c = inv_lt * 100.0 * 0.3

    score = part_a + part_b + part_c
    out["supplier_score"] = np.clip(score, 0.0, 100.0)
    out["supplier_tier"] = out.apply(_tier_row, axis=1)
    return out


def _tier_row(row: pd.Series) -> str:
    s = float(row.get("supplier_score", 0))
    r = float(row.get("risk_score", 0))
    quad = str(row.get("quadrante", ""))

    if r >= 75 and s < 55:
        return "High Risk"
    if s >= 82 and quad == "Estratégico":
        return "Top Strategic"
    if s >= 72:
        return "Preferred"
    if s >= 55:
        return "Approved"
    return "High Risk"
