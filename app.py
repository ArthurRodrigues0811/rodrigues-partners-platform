"""Rodrigues & Partners | Supply Intelligence Platform — aplicação principal Streamlit."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
_modules = str(ROOT / "modules")
if _modules not in sys.path:
    sys.path.append(_modules)

import action_plan
import data_ingestion
import data_processing
import export as export_module
import kraljic_model
import risk_model
import scoring
import streamlit as st
import visualization


def _load_css() -> None:
    p = ROOT / "assets" / "styles.css"
    if p.exists():
        st.markdown(f"<style>{p.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    st.markdown(
        """
        <style>
        div[data-testid="stMetric"]:nth-of-type(1) [data-testid="stMetricValue"] {
            color: #C9A227 !important;
        }
        div[data-testid="stMetric"]:nth-of-type(2) [data-testid="stMetricValue"] {
            color: #2E8B57 !important;
        }
        div[data-testid="stMetric"]:nth-of-type(3) [data-testid="stMetricValue"] {
            color: #1a1a1a !important;
        }
        div[data-testid="stMetric"]:nth-of-type(4) [data-testid="stMetricValue"] {
            color: #FF8C00 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def _read_sample_csv(path_str: str) -> bytes:
    p = Path(path_str)
    if not p.exists():
        return b""
    return p.read_bytes()


@st.cache_data(show_spinner=True)
def _run_pipeline(_payload: bytes, filename: str) -> tuple[dict, str]:
    try:
        bio = io.BytesIO(_payload)
        raw = data_ingestion.ingest_file(bio, filename or "data.csv")
        df, warns = data_processing.validate_and_prepare(raw)
        df = kraljic_model.classificar_kraljic(df)
        df = risk_model.compute_risk_scores(df, refit=True)
        df = scoring.compute_supplier_scores(df)
        df = action_plan.build_action_plan(df)
        return {"ok": True, "df": df, "warns": warns}, ""
    except Exception as exc:  # noqa: BLE001
        return {"ok": False}, str(exc)


def _format_brl(x: float) -> str:
    return f"R$ {x:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")


def compute_insights(df: pd.DataFrame) -> list[str]:
    lines: list[str] = []
    if df is None or df.empty:
        return ["Sem dados para gerar insights."]
    top_r = df.nlargest(3, "risk_score")[["fornecedor", "risk_score"]]
    names = ", ".join(f"{r.fornecedor} ({r.risk_score:.0f})" for r in top_r.itertuples())
    lines.append(f"Principais riscos: {names}.")

    spend = df.groupby("fornecedor", as_index=False)["gasto_anual"].sum()
    total = float(spend["gasto_anual"].sum()) or 1.0
    top3 = spend.nlargest(3, "gasto_anual")["gasto_anual"].sum()
    lines.append(f"Concentração de gasto no top 3: {top3 / total:.0%} do spend total.")

    lev = df[df["quadrante"] == "Alavancagem"]
    if not lev.empty:
        s = float(lev["gasto_anual"].sum())
        lines.append(
            f"Oportunidade de savings em Alavancagem: ~{s/total:.0%} do gasto com base competitiva favorável."
        )

    strat = df[df["quadrante"] == "Estratégico"]
    if not strat.empty:
        lines.append(
            f"Carteira estratégica concentra {len(strat)} fornecedores críticos para governança reforçada."
        )
    return lines


def pd_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = [
        ("Fornecedores", int(df["fornecedor"].nunique())),
        ("Gasto total", float(df["gasto_anual"].sum())),
        ("Risk médio", float(df["risk_score"].mean())),
        ("Supplier score médio", float(df["supplier_score"].mean())),
    ]
    return pd.DataFrame(rows, columns=["métrica", "valor"])


def main() -> None:
    st.set_page_config(
        page_title="Rodrigues & Partners | Supply Intelligence",
        page_icon="◆",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _load_css()

    logo = ROOT / "assets" / "logo.png"
    c0, c1 = st.columns([0.12, 0.88])
    with c0:
        if logo.exists():
            st.image(str(logo), use_container_width=True)
    with c1:
        st.markdown(
            '<div class="rp-header"><h1 class="rp-serif">Rodrigues &amp; Partners</h1>'
            "<h3 style='margin-top:0.2rem;font-weight:500;color:#6b6b6b;'>Supply Intelligence Platform</h3></div>",
            unsafe_allow_html=True,
        )

    sample_path = ROOT / "data" / "sample_data.csv"
    default_bytes = _read_sample_csv(str(sample_path))
    if not default_bytes:
        mock_df = data_ingestion.generate_mock_dataframe()
        default_bytes = mock_df.to_csv(index=False).encode("utf-8")
        default_name = "mock.csv"
    else:
        default_name = "sample_data.csv"

    with st.sidebar:
        st.markdown("### Fonte de dados")
        up = st.file_uploader("CSV ou XLSX", type=["csv", "xlsx"])
        st.caption("Encoding automático; aliases (supplier → fornecedor) suportados.")

        st.markdown("### Filtros")
        quad_opts = ["Estratégico", "Alavancagem", "Gargalo", "Não crítico"]
        quad_sel = st.multiselect("Quadrante", quad_opts, default=quad_opts)
        r_min, r_max = st.slider("Faixa de risk score", 0, 100, (0, 100))

    payload = up.getvalue() if up is not None else default_bytes
    fname = up.name if up is not None else default_name

    with st.spinner("Carregando e modelando dados…"):
        result, err = _run_pipeline(payload, fname)

    if err:
        st.error(f"Falha no processamento: {err}")
        return

    if not result.get("ok"):
        st.warning("Estado de dados inválido.")
        return

    df: pd.DataFrame = result["df"]
    warns = result.get("warns", [])
    for w in warns:
        st.info(w)

    view = df[df["quadrante"].isin(quad_sel)].copy()
    view = view[(view["risk_score"] >= r_min) & (view["risk_score"] <= r_max)]

    if view.empty:
        st.warning("Nenhum registro com os filtros selecionados.")
        return

    total_spend = float(view["gasto_anual"].sum())
    n_sup = int(view["fornecedor"].nunique())
    quad_pct = view["quadrante"].value_counts(normalize=True) * 100
    risk_exposure = float(view["risk_score"].mean())
    top_crit = view.sort_values(["risk_score", "gasto_anual"], ascending=[False, False]).head(5)[
        ["fornecedor", "risk_score", "gasto_anual", "quadrante"]
    ]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Total fornecedores", f"{n_sup}")
    with k2:
        st.metric("Gasto total", _format_brl(total_spend))
    with k3:
        p_est = float(quad_pct.get("Estratégico", 0.0))
        st.metric("% Quadrante Estratégico", f"{p_est:.1f}%")
    with k4:
        st.metric("Risk exposure (média)", f"{risk_exposure:.1f}")

    st.markdown("#### Top fornecedores críticos")
    st.dataframe(top_crit, use_container_width=True, hide_index=True)

    st.markdown("### Visualizações")
    g1, g2 = st.columns(2)
    with g1:
        st.plotly_chart(visualization.fig_kraljic_scatter(view), use_container_width=True)
    with g2:
        st.plotly_chart(visualization.fig_risk_bubble(view), use_container_width=True)

    st.markdown("### Ranking")
    rank_cols = [
        "fornecedor",
        "categoria",
        "quadrante",
        "risk_score",
        "supplier_score",
        "supplier_tier",
        "gasto_anual",
    ]
    ranking = view[rank_cols].sort_values("supplier_score", ascending=False)
    st.dataframe(ranking, use_container_width=True, hide_index=True)

    insights = compute_insights(view)
    st.markdown("### Insights automáticos")
    for line in insights:
        st.write(f"• {line}")

    st.markdown("### Plano de ação (amostra)")
    st.dataframe(
        view[["fornecedor", "quadrante", "risk_score", "supplier_score", "acao_recomendada"]].head(12),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Exportações")
    summary = pd_summary(view)
    e1, e2 = st.columns(2)
    with e1:
        xbytes = export_module.export_excel(view, ranking, summary)
        st.download_button(
            "Baixar Excel",
            data=xbytes,
            file_name="supply_intelligence.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    with e2:
        pdf_bytes = export_module.export_pdf(
            "Relatório Executivo — Supply Intelligence",
            view.head(20),
            insights,
        )
        st.download_button(
            "Baixar PDF",
            data=pdf_bytes,
            file_name="supply_intelligence.pdf",
            mime="application/pdf",
        )


if __name__ == "__main__":
    main()
