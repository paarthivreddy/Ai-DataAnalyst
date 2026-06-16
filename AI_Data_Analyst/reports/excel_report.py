"""
reports/excel_report.py
=======================
openpyxl Excel report generator.
Creates a multi-sheet workbook with:
  - Summary, KPIs, Raw Data, Numeric Stats, Correlation Matrix, Insights
"""

import io
import re
from datetime import datetime

import numpy as np
import pandas as pd
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    GradientFill,
    PatternFill,
    Side,
)
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.chart import BarChart, Reference


# ── Style Helpers ──────────────────────────────────────────────────────────────
def _fill(hex_color: str) -> PatternFill:
    return PatternFill(fill_type="solid", fgColor=hex_color.lstrip("#"))


def _font(bold=False, size=11, color="E0E6F1", name="Calibri") -> Font:
    return Font(bold=bold, size=size, color=color.lstrip("#"), name=name)


def _border() -> Border:
    thin = Side(style="thin", color="2A2D50")
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _center() -> Alignment:
    return Alignment(horizontal="center", vertical="center", wrap_text=True)


def _left() -> Alignment:
    return Alignment(horizontal="left", vertical="center", wrap_text=True)


# Color constants
C_HEADER_BG = "6C63FF"
C_HEADER_FG = "FFFFFF"
C_SUBHEADER_BG = "1A1D3A"
C_SUBHEADER_FG = "A0B0D0"
C_ROW_ODD = "0F1128"
C_ROW_EVEN = "141730"
C_ACCENT = "00D4AA"
C_PINK = "FF6B9D"
C_WARNING = "FFB347"
C_GOOD = "34D399"
C_BAD = "F87171"


def _style_header_row(ws, row: int, fg: str = C_HEADER_FG, bg: str = C_HEADER_BG):
    for cell in ws[row]:
        if cell.value is not None:
            cell.fill = _fill(bg)
            cell.font = _font(bold=True, color=fg)
            cell.alignment = _center()
            cell.border = _border()


def _style_data_rows(ws, start_row: int, end_row: int, num_cols: int):
    for r in range(start_row, end_row + 1):
        bg = C_ROW_ODD if r % 2 == 0 else C_ROW_EVEN
        for c in range(1, num_cols + 1):
            cell = ws.cell(row=r, column=c)
            cell.fill = _fill(bg)
            cell.font = _font(bold=False, color="C8D6EF")
            cell.alignment = _left()
            cell.border = _border()


def _auto_width(ws, min_width=10, max_width=45):
    for col in ws.columns:
        max_len = max(
            (len(str(cell.value)) if cell.value else 0 for cell in col),
            default=min_width,
        )
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(
            max(max_len + 2, min_width), max_width
        )


def _set_tab_color(ws, hex_color: str):
    ws.sheet_properties.tabColor = hex_color.lstrip("#")


# ── Sheet Builders ─────────────────────────────────────────────────────────────
def _build_summary_sheet(wb: Workbook, info, profile: dict, summary_text: str):
    ws = wb.active
    ws.title = "📋 Summary"
    _set_tab_color(ws, C_HEADER_BG)
    ws.sheet_view.showGridLines = False

    # Title
    ws.merge_cells("A1:D1")
    title_cell = ws["A1"]
    title_cell.value = "🤖 AI Data Analyst Report"
    title_cell.font = _font(bold=True, size=16, color=C_HEADER_FG)
    title_cell.fill = _fill(C_HEADER_BG)
    title_cell.alignment = _center()
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:D2")
    sub_cell = ws["A2"]
    sub_cell.value = f"Dataset: {info.filename} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    sub_cell.font = _font(size=11, color=C_SUBHEADER_FG)
    sub_cell.fill = _fill(C_SUBHEADER_BG)
    sub_cell.alignment = _center()
    ws.row_dimensions[2].height = 24

    # KPI Cards
    kpis = [
        ("Total Records", f"{info.num_rows:,}", C_ACCENT),
        ("Total Columns", str(info.num_cols), C_HEADER_BG),
        ("Numeric Features", str(len(info.numeric_cols)), C_ACCENT),
        ("Categorical Features", str(len(info.categorical_cols)), C_HEADER_BG),
        ("Missing Values", f"{sum(info.missing_values.values()):,}", C_WARNING),
        ("Duplicate Rows", f"{info.duplicate_rows:,}", C_PINK),
        ("Quality Score", f"{profile.get('quality_score', 0)}/100", C_GOOD),
        ("File Size", f"{info.file_size_mb} MB", C_SUBHEADER_BG),
    ]

    row = 4
    ws.cell(row=row, column=1, value="📊 Key Performance Indicators").font = _font(bold=True, size=12, color=C_HEADER_FG)
    ws.cell(row=row, column=1).fill = _fill(C_SUBHEADER_BG)
    ws.merge_cells(f"A{row}:D{row}")
    ws.row_dimensions[row].height = 28
    row += 1

    for metric, value, color in kpis:
        label_cell = ws.cell(row=row, column=1, value=metric)
        label_cell.font = _font(bold=False, size=11, color="A0B0D0")
        label_cell.fill = _fill(C_ROW_ODD)
        label_cell.alignment = _left()
        label_cell.border = _border()

        value_cell = ws.cell(row=row, column=2, value=value)
        value_cell.font = _font(bold=True, size=12, color=color if color != C_HEADER_BG else C_HEADER_FG)
        value_cell.fill = _fill(C_ROW_EVEN)
        value_cell.alignment = _center()
        value_cell.border = _border()
        ws.row_dimensions[row].height = 22
        row += 1

    # Summary text
    row += 1
    ws.cell(row=row, column=1, value="📝 Executive Summary").font = _font(bold=True, size=12, color=C_HEADER_FG)
    ws.cell(row=row, column=1).fill = _fill(C_SUBHEADER_BG)
    ws.merge_cells(f"A{row}:D{row}")
    row += 1

    ws.merge_cells(f"A{row}:D{row + 5}")
    summary_cell = ws.cell(row=row, column=1, value=summary_text or "No summary generated.")
    summary_cell.font = _font(size=10, color="C8D6EF")
    summary_cell.fill = _fill(C_ROW_ODD)
    summary_cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 20


def _build_kpi_sheet(wb: Workbook, info, profile: dict):
    ws = wb.create_sheet("📈 KPIs")
    _set_tab_color(ws, C_ACCENT)
    ws.sheet_view.showGridLines = False

    headers = ["Column", "Type", "Missing", "Missing %", "Unique", "Min", "Max", "Mean", "Std"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c, value=h)
    _style_header_row(ws, 1, fg=C_HEADER_FG, bg=C_ACCENT)
    ws.row_dimensions[1].height = 24

    num_stats = profile.get("numeric_stats", {})
    cat_stats = profile.get("categorical_stats", {})
    missing_counts = profile.get("missing", {}).get("counts", {})
    missing_pct = profile.get("missing", {}).get("pct", {})

    row = 2
    for col in info.columns:
        col_type = (
            "Numeric" if col in info.numeric_cols
            else "DateTime" if col in info.datetime_cols
            else "Categorical"
        )
        m_count = missing_counts.get(col, 0)
        m_pct = missing_pct.get(col, 0)

        s = num_stats.get(col, {})
        row_data = [
            col, col_type, m_count, f"{m_pct:.1f}%",
            cat_stats.get(col, {}).get("unique_count", s.get("count", "")),
            s.get("min", "—"), s.get("max", "—"),
            s.get("mean", "—"), s.get("std", "—"),
        ]
        for c, val in enumerate(row_data, 1):
            ws.cell(row=row, column=c, value=val)
        row += 1

    _style_data_rows(ws, 2, row - 1, len(headers))
    _auto_width(ws)


def _build_raw_data_sheet(wb: Workbook, df: pd.DataFrame, max_rows: int = 10000):
    ws = wb.create_sheet("📂 Raw Data")
    _set_tab_color(ws, "4FC3F7")
    ws.sheet_view.showGridLines = False

    preview = df.head(max_rows)
    # Write header
    for c, col in enumerate(preview.columns, 1):
        ws.cell(row=1, column=c, value=col)
    _style_header_row(ws, 1)
    ws.row_dimensions[1].height = 24

    # Write data
    for r, (_, row_data) in enumerate(preview.iterrows(), 2):
        for c, val in enumerate(row_data, 1):
            # Convert numpy types to native Python
            if isinstance(val, (np.integer,)):
                val = int(val)
            elif isinstance(val, (np.floating,)):
                val = float(val) if not np.isnan(val) else None
            ws.cell(row=r, column=c, value=val)

    _style_data_rows(ws, 2, len(preview) + 1, len(preview.columns))
    _auto_width(ws)


def _build_numeric_stats_sheet(wb: Workbook, profile: dict):
    ws = wb.create_sheet("📊 Numeric Stats")
    _set_tab_color(ws, C_PINK)
    ws.sheet_view.showGridLines = False

    headers = ["Column", "Count", "Mean", "Std", "Min", "25%", "Median", "75%", "Max", "Skewness", "Kurtosis", "Outliers"]
    for c, h in enumerate(headers, 1):
        ws.cell(row=1, column=c, value=h)
    _style_header_row(ws, 1, bg=C_PINK)
    ws.row_dimensions[1].height = 24

    num_stats = profile.get("numeric_stats", {})
    outliers = profile.get("outliers", {})
    row = 2
    for col, s in num_stats.items():
        out = outliers.get(col, {})
        row_data = [
            col, s["count"], s["mean"], s["std"],
            s["min"], s["25%"], s["median"], s["75%"], s["max"],
            s["skewness"], s["kurtosis"],
            f"{out.get('count', 0)} ({out.get('pct', 0):.1f}%)" if out else "0",
        ]
        for c, val in enumerate(row_data, 1):
            ws.cell(row=row, column=c, value=val)
        row += 1

    _style_data_rows(ws, 2, row - 1, len(headers))
    _auto_width(ws)


def _build_correlation_sheet(wb: Workbook, profile: dict):
    ws = wb.create_sheet("🔗 Correlation")
    _set_tab_color(ws, C_WARNING)
    ws.sheet_view.showGridLines = False

    corr = profile.get("correlation", {})
    if not corr:
        ws.cell(row=1, column=1, value="Not enough numeric columns for correlation.")
        return

    corr_df = pd.DataFrame(corr)
    cols = corr_df.columns.tolist()

    # Header row
    ws.cell(row=1, column=1, value="")
    for c, col in enumerate(cols, 2):
        ws.cell(row=1, column=c, value=col)
    _style_header_row(ws, 1)
    ws.row_dimensions[1].height = 24

    # Data rows with conditional coloring
    for r, row_col in enumerate(cols, 2):
        ws.cell(row=r, column=1, value=row_col)
        ws.cell(row=r, column=1).font = _font(bold=True, color=C_HEADER_FG)
        ws.cell(row=r, column=1).fill = _fill(C_HEADER_BG)
        ws.cell(row=r, column=1).alignment = _center()

        for c, col_col in enumerate(cols, 2):
            val = corr_df.loc[row_col, col_col] if row_col in corr_df.index else 0
            cell = ws.cell(row=r, column=c, value=round(float(val), 3))
            cell.alignment = _center()
            cell.border = _border()
            # Color by correlation strength
            if abs(val) > 0.7:
                cell.fill = _fill(C_GOOD) if val > 0 else _fill(C_BAD)
                cell.font = _font(bold=True, color="0F1128")
            elif abs(val) > 0.4:
                cell.fill = _fill(C_WARNING)
                cell.font = _font(bold=False, color="0F1128")
            else:
                bg = C_ROW_ODD if r % 2 == 0 else C_ROW_EVEN
                cell.fill = _fill(bg)
                cell.font = _font(color="C8D6EF")

    _auto_width(ws, min_width=10, max_width=16)


def _build_insights_sheet(wb: Workbook, insights_text: str):
    ws = wb.create_sheet("💡 Insights")
    _set_tab_color(ws, C_GOOD)
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:C1")
    ws["A1"].value = "💡 AI-Generated Business Insights"
    ws["A1"].font = _font(bold=True, size=14, color=C_HEADER_FG)
    ws["A1"].fill = _fill(C_SUBHEADER_BG)
    ws["A1"].alignment = _center()
    ws.row_dimensions[1].height = 32

    if not insights_text:
        ws.cell(row=2, column=1, value="No insights available.")
        return

    # Strip markdown formatting
    clean = re.sub(r"[*#`]", "", insights_text)
    row = 2
    for line in clean.split("\n"):
        line = line.strip()
        if not line:
            row += 1
            continue
        cell = ws.cell(row=row, column=1, value=line)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cell.font = _font(size=10, color="C8D6EF")
        bg = C_ROW_ODD if row % 2 == 0 else C_ROW_EVEN
        cell.fill = _fill(bg)
        ws.row_dimensions[row].height = 18
        row += 1

    ws.merge_cells(f"A2:C{max(row - 1, 2)}")
    ws.column_dimensions["A"].width = 100


# ── Main Excel Generator ───────────────────────────────────────────────────────
def generate_excel(
    df: pd.DataFrame,
    info,
    profile: dict,
    insights_text: str = "",
    summary_text: str = "",
) -> bytes:
    """
    Generate a complete Excel workbook report.

    Returns:
        Excel workbook as bytes (ready for st.download_button).
    """
    wb = Workbook()

    _build_summary_sheet(wb, info, profile, summary_text)
    _build_kpi_sheet(wb, info, profile)
    _build_raw_data_sheet(wb, df)
    _build_numeric_stats_sheet(wb, profile)
    _build_correlation_sheet(wb, profile)
    _build_insights_sheet(wb, insights_text)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
