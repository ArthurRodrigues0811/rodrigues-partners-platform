"""Classificação Kraljic (quatro quadrantes) com base em impacto e risco (1–10)."""

from __future__ import annotations

import numpy as np
import pandas as pd

THRESHOLD = 5.0


def classificar_kraljic(df: pd.DataFrame) -> pd.DataFrame:
    """
    Regras padrão:
    - impacto >= T e risco >= T → Estratégico
    - impacto >= T e risco < T → Alavancagem
    - impacto < T e risco >= T → Gargalo
    - impacto < T e risco < T → Não crítico
    """
    out = df.copy()
    imp = pd.to_numeric(out["impacto_financeiro"], errors="coerce").fillna(5.0).to_numpy()
    rsk = pd.to_numeric(out["risco_fornecimento"], errors="coerce").fillna(5.0).to_numpy()

    quad = np.full(len(imp), "Não crítico", dtype=object)
    quad[(imp >= THRESHOLD) & (rsk >= THRESHOLD)] = "Estratégico"
    quad[(imp >= THRESHOLD) & (rsk < THRESHOLD)] = "Alavancagem"
    quad[(imp < THRESHOLD) & (rsk >= THRESHOLD)] = "Gargalo"

    out["quadrante"] = pd.Series(quad, index=out.index, dtype="string")
    return out
