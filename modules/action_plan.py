"""Recomendações dinâmicas por quadrante, risco e supplier score."""

from __future__ import annotations

from typing import List

import pandas as pd


def recommend_for_row(row: pd.Series) -> str:
    quad = str(row.get("quadrante", ""))
    risk = float(row.get("risk_score", 0))
    score = float(row.get("supplier_score", 0))

    actions: List[str] = []

    if quad == "Estratégico":
        actions.append("Governança conjunta e planos de continuidade com SLA premium.")
        actions.append("Diversificação controlada: segundo fornecedor qualificado em roadmap 12–18m.")
    elif quad == "Alavancagem":
        actions.append("Negociação de volume e leilões táticos para capturar savings sem elevar risco.")
        actions.append("Padronização de especificações para ampliar base competitiva.")
    elif quad == "Gargalo":
        actions.append("Segurança de suprimento: estoque estratégico, contratos com incentivos à performance.")
        actions.append("Desenho de alternativas técnicas e homologação acelerada.")
    else:
        actions.append("Processos transacionais enxutos; automação de pedidos e faturamento.")
        actions.append("Monitoramento leve em cadência trimestral.")

    if risk >= 70:
        actions.append("Alerta vermelho: workshop de mitigação em 30 dias e mapa de dependências atualizado.")
    elif risk >= 45:
        actions.append("Monitoramento reforçado mensal com indicadores de lead time e qualidade.")

    if score < 55:
        actions.append("Revisão de segmentação: fornecedor em zona de fragilidade — plano de recuperação.")
    elif score >= 80:
        actions.append("Potencial parceria estratégica: alinhar inovação e roadmap de ESG.")

    return " ".join(actions)


def build_action_plan(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["acao_recomendada"] = out.apply(recommend_for_row, axis=1)
    return out
