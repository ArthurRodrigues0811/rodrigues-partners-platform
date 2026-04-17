"""Exportação Excel (OpenPyXL) e PDF (ReportLab)."""

from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd
from openpyxl import load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _style_sheet(ws) -> None:
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="2E8B57")
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")


def export_excel(df: pd.DataFrame, ranking: pd.DataFrame, summary: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Dados")
        ranking.to_excel(writer, index=False, sheet_name="Ranking")
        summary.to_excel(writer, index=False, sheet_name="Sumário")

    buf.seek(0)
    wb = load_workbook(buf)
    for name in wb.sheetnames:
        _style_sheet(wb[name])

    if "quadrante" in df.columns and not df.empty:
        counts = df["quadrante"].value_counts()
        ws = wb["Sumário"]
        start = ws.max_row + 2
        ws.cell(row=start, column=1, value="Quadrante")
        ws.cell(row=start, column=2, value="Fornecedores")
        for i, (q, v) in enumerate(counts.items(), start=1):
            ws.cell(row=start + i, column=1, value=str(q))
            ws.cell(row=start + i, column=2, value=int(v))

        chart = BarChart()
        chart.title = "Distribuição Kraljic"
        data = Reference(ws, min_col=2, min_row=start, max_row=start + len(counts))
        cats = Reference(ws, min_col=1, min_row=start + 1, max_row=start + len(counts))
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        chart.height = 9
        chart.width = 18
        ws.add_chart(chart, "D1")

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_pdf(
    title: str,
    df_head: pd.DataFrame,
    insights: List[str],
    chart_note: str = "Gráficos interativos disponíveis na aplicação web.",
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=title,
    )
    styles = getSampleStyleSheet()
    story: list = []

    story.append(Paragraph(f"<b>{title}</b>", styles["Title"]))
    story.append(Spacer(1, 0.6 * cm))
    story.append(
        Paragraph(
            f"<font size=10 color='#6b6b6b'>Gerado em {datetime.now():%d/%m/%Y %H:%M} — "
            "Rodrigues &amp; Partners | Supply Intelligence</font>",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 1 * cm))
    story.append(Paragraph("<b>Insights automáticos</b>", styles["Heading2"]))
    for ins in insights:
        story.append(Paragraph(f"• {ins}", styles["BodyText"]))
        story.append(Spacer(1, 0.2 * cm))

    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("<b>Amostra analítica</b>", styles["Heading2"]))
    story.append(Paragraph(chart_note, styles["Italic"]))
    story.append(Spacer(1, 0.4 * cm))

    table_data = [list(df_head.columns)] + df_head.astype(str).values.tolist()
    tbl = Table(table_data, repeatRows=1, hAlign="LEFT")
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E8B57")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#e0e0e0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
            ]
        )
    )
    story.append(tbl)

    doc.build(story)
    return buf.getvalue()


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
