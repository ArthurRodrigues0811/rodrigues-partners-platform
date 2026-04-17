"""Validação, imputação e preparação do dataset analítico."""

from __future__ import annotations

from typing import Tuple

import pandas as pd

from data_ingestion import coerce_numeric_spend, ensure_derived_columns


REQUIRED = [
    "fornecedor",
    "categoria",
    "gasto_anual",
    "impacto_financeiro",
    "risco_fornecimento",
    "lead_time",
    "variabilidade_preco",
    "dependencia_fornecedor",
    "criticidade_operacional",
]


def _clip_scale(series: pd.Series, name: str) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    s = s.fillna(s.median()).fillna(5.0)
    return s.clip(1.0, 10.0)


def validate_and_prepare(df: pd.DataFrame) -> Tuple[pd.DataFrame, list[str]]:
    """
    Garante colunas obrigatórias, sem nulos nas métricas, escalas 1–10 onde aplicável.
    Retorna (dataframe, lista de avisos).
    """
    warnings: list[str] = []
    out = df.copy()

    missing = [c for c in REQUIRED if c not in out.columns]
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes após ingestão: {missing}")

    out = coerce_numeric_spend(out)
    out = ensure_derived_columns(out)

    out["gasto_anual"] = pd.to_numeric(out["gasto_anual"], errors="coerce")
    if out["gasto_anual"].isna().any():
        med = float(out["gasto_anual"].median()) if out["gasto_anual"].notna().any() else 0.0
        out["gasto_anual"] = out["gasto_anual"].fillna(med)
        warnings.append("gasto_anual: valores inválidos preenchidos com mediana.")

    for col in [
        "impacto_financeiro",
        "risco_fornecimento",
        "variabilidade_preco",
        "dependencia_fornecedor",
        "criticidade_operacional",
    ]:
        out[col] = _clip_scale(out[col], col)

    out["lead_time"] = pd.to_numeric(out["lead_time"], errors="coerce")
    out["lead_time"] = out["lead_time"].fillna(out["lead_time"].median()).clip(lower=1.0)

    out["fornecedor"] = out["fornecedor"].astype(str).str.strip()
    out["categoria"] = out["categoria"].astype(str).str.strip()

    empty_mask = out["fornecedor"].eq("")
    if empty_mask.any():
        for i, idx in enumerate(out.index[empty_mask]):
            out.at[idx, "fornecedor"] = f"Fornecedor_{i}"
        warnings.append("Linhas com fornecedor vazio receberam rótulo sintético.")

    dup = out.duplicated(subset=["fornecedor", "categoria"]).sum()
    if dup:
        warnings.append(f"{int(dup)} duplicatas (fornecedor+categoria) mantidas — revise na fonte.")

    return out.reset_index(drop=True), warnings
