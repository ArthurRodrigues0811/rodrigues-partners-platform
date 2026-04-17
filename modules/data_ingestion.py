"""Ingestão robusta de CSV/XLSX com encoding, normalização e fallbacks de colunas."""

from __future__ import annotations

import io
import re
from typing import BinaryIO, Dict, List, Optional, Tuple

import chardet
import numpy as np
import pandas as pd


COLUMN_ALIASES: Dict[str, List[str]] = {
    "fornecedor": [
        "fornecedor",
        "supplier",
        "vendor",
        "nome_fornecedor",
        "razao_social",
        "empresa",
    ],
    "categoria": ["categoria", "category", "familia", "classe", "segmento"],
    "gasto_anual": [
        "gasto_anual",
        "spend",
        "annual_spend",
        "valor",
        "custo_anual",
        "total_gasto",
    ],
    "impacto_financeiro": [
        "impacto_financeiro",
        "financial_impact",
        "impacto",
        "business_impact",
    ],
    "risco_fornecimento": [
        "risco_fornecimento",
        "supply_risk",
        "risco",
        "supply_risk_score",
    ],
}


def _normalize_colname(name: str) -> str:
    s = str(name).strip().lower()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^a-z0-9_]", "", s)
    return s


def detect_encoding(raw: bytes) -> str:
    """Detecta encoding com chardet; fallback utf-8."""
    if not raw:
        return "utf-8"
    guess = chardet.detect(raw)
    enc = (guess.get("encoding") or "utf-8").lower()
    if enc in {"ascii", "windows-1252", "iso-8859-1", "latin-1"}:
        return enc if enc != "ascii" else "utf-8"
    return enc if guess.get("confidence", 0) > 0.55 else "utf-8"


def parse_brazilian_currency(series: pd.Series) -> pd.Series:
    """Converte strings tipo 'R$ 1.234,56' para float."""

    def _one(v) -> float:
        if pd.isna(v):
            return np.nan
        if isinstance(v, (int, float, np.floating)):
            return float(v)
        s = str(v).strip()
        if not s:
            return np.nan
        s = re.sub(r"r\$\s*", "", s, flags=re.IGNORECASE)
        s = s.replace(".", "").replace(",", ".")
        s = re.sub(r"[^\d.\-]", "", s)
        try:
            return float(s) if s not in {"", "-", "."} else np.nan
        except ValueError:
            return np.nan

    return series.map(_one)


def _read_csv_bytes(data: bytes) -> pd.DataFrame:
    enc = detect_encoding(data[:50000])
    for encoding in [enc, "utf-8", "cp1252", "latin-1"]:
        try:
            return pd.read_csv(io.BytesIO(data), encoding=encoding, sep=None, engine="python")
        except Exception:
            continue
    return pd.read_csv(io.BytesIO(data), encoding="utf-8", errors="replace")


def _read_excel(source: BinaryIO) -> pd.DataFrame:
    return pd.read_excel(source, engine="openpyxl")


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [_normalize_colname(c) for c in out.columns]
    return out


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Mapeia aliases para nomes canônicos."""
    cols = list(df.columns)
    rename: Dict[str, str] = {}
    used = set()

    for target, aliases in COLUMN_ALIASES.items():
        found = False
        for a in aliases:
            na = _normalize_colname(a)
            for c in cols:
                if c in used:
                    continue
                if c == na:
                    rename[c] = target
                    used.add(c)
                    found = True
                    break
            if found:
                break

    return df.rename(columns=rename)


def _simulate_column(rng: np.random.Generator, n: int, low: float, high: float) -> np.ndarray:
    return np.clip(rng.uniform(low, high, size=n), 1.0, 10.0)


def ensure_derived_columns(df: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    """Garante colunas extras com valores simulados se ausentes."""
    out = df.copy()
    n = len(out)
    rng = np.random.default_rng(seed)

    defaults = {
        "lead_time": (3.0, 45.0),
        "variabilidade_preco": (1.0, 10.0),
        "dependencia_fornecedor": (1.0, 10.0),
        "criticidade_operacional": (1.0, 10.0),
    }
    for col, (lo, hi) in defaults.items():
        if col not in out.columns:
            out[col] = _simulate_column(rng, n, lo, hi)
        else:
            out[col] = pd.to_numeric(out[col], errors="coerce")
            if out[col].isna().all():
                out[col] = _simulate_column(rng, n, lo, hi)
            else:
                out[col] = out[col].fillna(out[col].median()).fillna(5.0)
    return out


def ingest_file(uploaded: BinaryIO, filename: str) -> pd.DataFrame:
    """Lê CSV ou XLSX e retorna DataFrame bruto com colunas normalizadas."""
    name = (filename or "").lower()
    raw = uploaded.read() if hasattr(uploaded, "read") else uploaded

    if name.endswith(".xlsx") or name.endswith(".xls"):
        bio = io.BytesIO(raw)
        df = _read_excel(bio)
    else:
        if isinstance(raw, str):
            raw = raw.encode("utf-8", errors="replace")
        df = _read_csv_bytes(raw)

    df = normalize_columns(df)
    df = map_columns(df)
    return df


def coerce_numeric_spend(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "gasto_anual" in out.columns:
        if out["gasto_anual"].dtype == object:
            out["gasto_anual"] = parse_brazilian_currency(out["gasto_anual"])
        out["gasto_anual"] = pd.to_numeric(out["gasto_anual"], errors="coerce")
    return out


def generate_mock_dataframe(n: int = 48, seed: int = 11) -> pd.DataFrame:
    """Dataset sintético quando não há arquivo ou upload vazio."""
    rng = np.random.default_rng(seed)
    categorias = np.array(["TI & Cloud", "Logística", "Matéria-prima", "MRO", "Serviços profissionais"])
    rows = []
    for i in range(n):
        rows.append(
            {
                "fornecedor": f"Fornecedor Sigma {i+1:02d}",
                "categoria": str(rng.choice(categorias)),
                "gasto_anual": float(rng.uniform(120_000, 4_500_000)),
                "impacto_financeiro": float(rng.uniform(2.5, 9.8)),
                "risco_fornecimento": float(rng.uniform(2.0, 9.5)),
                "lead_time": float(rng.integers(5, 55)),
                "variabilidade_preco": float(rng.uniform(1.5, 9.5)),
                "dependencia_fornecedor": float(rng.uniform(2.0, 9.8)),
                "criticidade_operacional": float(rng.uniform(2.0, 9.8)),
            }
        )
    return pd.DataFrame(rows)
