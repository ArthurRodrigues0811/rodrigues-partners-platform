"""Gráficos Plotly (template plotly_white) para Kraljic e risco x score."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

COLOR_MAP = {
    "Estratégico": "#C9A227",
    "Alavancagem": "#2E8B57",
    "Gargalo": "#FF8C00",
    "Não crítico": "#A9A9A9",
}


def _base_layout(title: str) -> dict:
    return dict(
        template="plotly_white",
        title=dict(text=title, font=dict(size=18, color="#1a1a1a")),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(family="DM Sans, sans-serif", color="#1a1a1a"),
        margin=dict(l=48, r=24, t=64, b=48),
    )


def fig_kraljic_scatter(df: pd.DataFrame) -> go.Figure:
    if df is None or df.empty:
        fig = go.Figure()
        fig.update_layout(**_base_layout("Matriz de Kraljic"))
        fig.add_annotation(text="Sem dados para exibir", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False)
        return fig

    d = df.copy()

    fig = go.Figure()
    for quad, g in d.groupby("quadrante"):
        fig.add_trace(
            go.Scatter(
                x=g["risco_fornecimento"],
                y=g["impacto_financeiro"],
                mode="markers",
                name=str(quad),
                marker=dict(
                    size=np_clip_size(g["gasto_anual"]),
                    color=COLOR_MAP.get(str(quad), "#A9A9A9"),
                    opacity=0.85,
                    line=dict(width=0.5, color="rgba(255,255,255,0.85)"),
                ),
                text=g["fornecedor"],
                customdata=g["gasto_anual"],
                hovertemplate=(
                    "<b>%{text}</b><br>Risco fornecimento: %{x}<br>"
                    "Impacto financeiro: %{y}<br>Gasto: %{customdata:,.0f}<extra></extra>"
                ),
            )
        )

    fig.add_hline(y=5, line_dash="dash", line_color="#cfcfcf", line_width=1)
    fig.add_vline(x=5, line_dash="dash", line_color="#cfcfcf", line_width=1)

    fig.update_layout(
        **_base_layout("Matriz de Kraljic"),
        xaxis_title="Risco de fornecimento (1–10)",
        yaxis_title="Impacto financeiro (1–10)",
        legend_title_text="Quadrante",
        showlegend=True,
    )
    fig.update_xaxes(range=[0.5, 10.5], dtick=1)
    fig.update_yaxes(range=[0.5, 10.5], dtick=1)
    return fig


def fig_risk_bubble(df: pd.DataFrame) -> go.Figure:
    if df is None or df.empty:
        fig = go.Figure()
        fig.update_layout(**_base_layout("Exposição: Risco vs Supplier Score"))
        fig.add_annotation(text="Sem dados para exibir", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False)
        return fig

    d = df.copy()

    fig = go.Figure()
    for quad, g in d.groupby("quadrante"):
        fig.add_trace(
            go.Scatter(
                x=g["risk_score"],
                y=g["supplier_score"],
                mode="markers",
                name=str(quad),
                marker=dict(
                    size=np_clip_size(g["gasto_anual"]),
                    color=COLOR_MAP.get(str(quad), "#A9A9A9"),
                    opacity=0.88,
                    line=dict(width=0.5, color="rgba(255,255,255,0.85)"),
                ),
                text=g["fornecedor"],
                customdata=g["gasto_anual"],
                hovertemplate=(
                    "<b>%{text}</b><br>Risk score: %{x:.1f}<br>"
                    "Supplier score: %{y:.1f}<br>Gasto: %{customdata:,.0f}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        **_base_layout("Exposição: Risco vs Supplier Score"),
        xaxis_title="Risk score (0–100)",
        yaxis_title="Supplier score (0–100)",
        legend_title_text="Quadrante",
    )
    fig.update_xaxes(range=[0, 100])
    fig.update_yaxes(range=[0, 100])
    return fig


def np_clip_size(spend: pd.Series) -> list[float]:
    s = pd.to_numeric(spend, errors="coerce").fillna(0).to_numpy()
    if len(s) == 0:
        return []
    lo, hi = float(np.percentile(s, 10)), float(np.percentile(s, 90))
    if hi <= lo:
        hi = lo + 1.0
    norm = (s - lo) / (hi - lo)
    norm = np.clip(norm, 0, 1)
    return (10 + norm * 34).tolist()
