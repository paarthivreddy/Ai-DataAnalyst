"""
Excel report generator using openpyxl.
"""

import io
from datetime import datetime
import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, Reference

from core.kpi_engine import KPICard
from core.data_profiler import ProfileResult


# ─── Color Palette ─────────────────────────────────────────────────────────────
ACCENT_PURPLE = "6C63FF"
DARK_BG = "0F111A"
CARD_BG = "1A1F32"
TEXT_LIGHT = "E0E6F1"
MUTED_BLUE = "8C9BB9"
GREEN = "00D4AA"
RED = "FF6B6B"
ORANGE = "FFB347"
TEAL = "4ECDC4"
HEADER_FILL = PatternFill("solid", fgColor=ACCENT_PURPLE)
ALT_FILL_1 = PatternFill("solid", fgColor=CARD_BG)
ALT_FILL_2 = PatternFill("solid", fgColor="1E2438")
DARK_FILL = PatternFill("solid", fgColor=DARK_BG)

HEADER_FONT = Font(name="Calibri", bold=True, color=TEXT_LIGHT, size=11)
BODY_FONT = Font(name="Calibri", color=TEXT_LIGHT, size=10)
TITLE_FONT = Font(name="Calibri", bold=True, color=ACCENT_PURPLE, size=16)
MUTED_FONT = Font(name="Calibri", color=MUTED_BLUE, size=9)

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center")
thin_border_side = Side(style="thin", color="2A3148")
THIN_BORDER = Border(
    left=thin_border_side, right=thin_border_side,
    top=thin_border_side, bottom=thin_border_side,
)


def _set_col_widths(ws, widths: dict):
    for col_letter, width in widths.items():
        ws.column_dimensions[col_letter].width = width


def _style_header_row(ws, row: int, ncols: int):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = THIN_BORDER


def generate_excel(
    df: pd.DataFrame,
    profile: ProfileResult,
    kpi_cards: list[KPICard],
    insights_markdown: str,
    filename: str = "dataset",
) -> bytes:
    """
    Generate a styled Excel workbook and return the bytes.
    Contains sheets: Summary, KPIs, Raw Data, Column Profile, Correlations, Insights
    """
    wb = Workbook()
    wb.remove(wb.active)  # remove default sheet

    _sheet_summary(wb, filename, profile, kpi_cards)
    _sheet_kpis(wb, kpi_cards)
    _sheet_raw_data(wb, df)
    _sheet_column_profile(wb, profile)
    _sheet_correlations(wb, profile)
    _sheet_insights(wb, insights_markdown)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def _sheet_summary(wb: Workbook, filename: str, profile: ProfileResult, kpi_cards: list):
    """Overview summary sheet."""
    ws = wb.create_sheet("📋 Summary")
    ws.sheet_view.showGridLines = False

    # Background
    for row in ws.iter_rows(min_row=1, max_row=60, min_col=1, max_col=20):
        for cell in row:
            cell.fill = DARK_FILL

    # Title
    ws.merge_cells("B2:K2")
    ws["B2"] = "🤖 AI Data Analyst — Intelligence Report"
    ws["B2"].font = TITLE_FONT
    ws["B2"].alignment = CENTER

    ws.merge_cells("B3:K3")
    ws["B3"] = f"Dataset: {filename}  |  Generated: {datetime.now().strftime('%B %d, %Y')}"
    ws["B3"].font = MUTED_FONT
    ws["B3"].alignment = CENTER

    # Dataset stats
    stats = [
        ("Total Rows", f"{profile.num_rows:,}"),
        ("Total Columns", str(profile.num_cols)),
        ("Missing Values", f"{profile.missing_pct}%"),
        ("Duplicate Rows", f"{profile.duplicate_rows:,}"),
        ("Memory Usage", f"{profile.memory_usage_mb} MB"),
        ("Quality Score", f"{profile.quality_score}/100 ({profile.quality_grade})"),
        ("Numeric Columns", str(len(profile.numeric_cols))),
        ("Categorical Columns", str(len(profile.categorical_cols))),
    ]

    ws.merge_cells("B5:K5")
    ws["B5"] = "DATASET OVERVIEW"
    ws["B5"].font = Font(name="Calibri", bold=True, color=ACCENT_PURPLE, size=12)
    ws["B5"].alignment = LEFT

    for i, (label, val) in enumerate(stats):
        row = 6 + i
        ws.cell(row=row, column=2).value = label
        ws.cell(row=row, column=2).font = Font(name="Calibri", color=MUTED_BLUE, size=10)
        ws.cell(row=row, column=2).fill = ALT_FILL_1
        ws.cell(row=row, column=2).alignment = LEFT

        ws.cell(row=row, column=3).value = val
        ws.cell(row=row, column=3).font = Font(name="Calibri", bold=True, color=TEXT_LIGHT, size=10)
        ws.cell(row=row, column=3).fill = ALT_FILL_1
        ws.cell(row=row, column=3).alignment = LEFT

    # Top KPIs quick view
    if kpi_cards:
        ws.merge_cells("B15:K15")
        ws["B15"] = "TOP KPIs"
        ws["B15"].font = Font(name="Calibri", bold=True, color=ACCENT_PURPLE, size=12)
        ws["B15"].alignment = LEFT

        for i, kpi in enumerate(kpi_cards[:6]):
            col = 2 + i * 2
            ws.cell(row=16, column=col).value = kpi.name
            ws.cell(row=16, column=col).font = MUTED_FONT
            ws.cell(row=16, column=col).fill = ALT_FILL_1

            color = GREEN if kpi.trend == "up" else RED if kpi.trend == "down" else TEXT_LIGHT
            ws.cell(row=17, column=col).value = f"{kpi.unit}{kpi.formatted_value}" if kpi.unit == "$" else f"{kpi.formatted_value}{kpi.unit}"
            ws.cell(row=17, column=col).font = Font(name="Calibri", bold=True, color=color, size=13)
            ws.cell(row=17, column=col).fill = ALT_FILL_2

            trend_txt = f"{kpi.trend_icon} {kpi.delta_pct:+.1f}%" if kpi.delta_pct else kpi.trend_icon
            ws.cell(row=18, column=col).value = trend_txt
            ws.cell(row=18, column=col).font = Font(name="Calibri", color=color, size=9)
            ws.cell(row=18, column=col).fill = ALT_FILL_2

    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["C"].width = 20
    for c in "DEFGHIJK":
        ws.column_dimensions[c].width = 14
    ws.row_dimensions[1].height = 8
    ws.row_dimensions[2].height = 30


def _sheet_kpis(wb: Workbook, kpi_cards: list):
    """Detailed KPI sheet."""
    ws = wb.create_sheet("📊 KPIs")
    ws.sheet_view.showGridLines = False

    for row in ws.iter_rows(min_row=1, max_row=100, min_col=1, max_col=15):
        for cell in row:
            cell.fill = DARK_FILL

    headers = ["KPI Name", "Value", "Formatted", "Unit", "Trend", "Trend Icon", "Delta", "Delta %", "Description"]
    for c, h in enumerate(headers, 1):
        ws.cell(row=2, column=c + 1).value = h
    _style_header_row(ws, 2, len(headers) + 2)

    for i, kpi in enumerate(kpi_cards):
        row = 3 + i
        fill = ALT_FILL_1 if i % 2 == 0 else ALT_FILL_2
        color = GREEN if kpi.trend == "up" else RED if kpi.trend == "down" else TEXT_LIGHT
        trend_color_fill = PatternFill("solid", fgColor=("1a3a2a" if kpi.trend == "up" else "3a1a1a" if kpi.trend == "down" else CARD_BG))

        values = [
            kpi.name, round(kpi.value, 2), kpi.formatted_value, kpi.unit,
            kpi.trend, kpi.trend_icon,
            kpi.delta if kpi.delta is not None else "—",
            f"{kpi.delta_pct:+.1f}%" if kpi.delta_pct is not None else "—",
            kpi.description,
        ]
        for j, val in enumerate(values):
            cell = ws.cell(row=row, column=j + 2)
            cell.value = val
            cell.fill = trend_color_fill if j == 4 else fill
            cell.font = Font(name="Calibri", color=color if j in [1, 4, 6, 7] else TEXT_LIGHT, size=10)
            cell.alignment = CENTER if j < 6 else LEFT
            cell.border = THIN_BORDER

    widths = {"B": 24, "C": 14, "D": 16, "E": 8, "F": 10, "G": 10, "H": 10, "I": 10, "J": 36}
    _set_col_widths(ws, widths)
    ws.row_dimensions[1].height = 6


def _sheet_raw_data(wb: Workbook, df: pd.DataFrame):
    """Raw data sheet with styled header."""
    ws = wb.create_sheet("📁 Raw Data")
    ws.sheet_view.showGridLines = False

    for row in ws.iter_rows(min_row=1, max_row=2, min_col=1, max_col=len(df.columns)):
        for cell in row:
            cell.fill = DARK_FILL

    # Headers
    for c, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=2, column=c)
        cell.value = col_name
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = THIN_BORDER

    # Data rows (limit to 10,000 for performance)
    max_rows = min(len(df), 10000)
    for r_idx, row in enumerate(df.head(max_rows).itertuples(index=False), 3):
        fill = ALT_FILL_1 if r_idx % 2 == 0 else ALT_FILL_2
        for c_idx, val in enumerate(row, 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.value = val if not (isinstance(val, float) and np.isnan(val)) else None
            cell.fill = fill
            cell.font = BODY_FONT
            cell.alignment = LEFT
            cell.border = THIN_BORDER

    # Auto-fit columns
    for c in range(1, len(df.columns) + 1):
        col_letter = get_column_letter(c)
        ws.column_dimensions[col_letter].width = max(12, min(30, len(str(df.columns[c - 1])) + 4))


def _sheet_column_profile(wb: Workbook, profile: ProfileResult):
    """Column profiling statistics sheet."""
    ws = wb.create_sheet("🔍 Column Profile")
    ws.sheet_view.showGridLines = False

    for row in ws.iter_rows(min_row=1, max_row=200, min_col=1, max_col=16):
        for cell in row:
            cell.fill = DARK_FILL

    headers = ["Column", "Type", "Kind", "Missing #", "Missing %", "Unique #", "Unique %",
               "Mean", "Std", "Min", "Max", "Median", "Top Value", "Top Value %"]
    for c, h in enumerate(headers, 2):
        ws.cell(row=2, column=c).value = h
    _style_header_row(ws, 2, len(headers) + 1)

    for i, (col, stats) in enumerate(profile.column_profiles.items()):
        row = 3 + i
        fill = ALT_FILL_1 if i % 2 == 0 else ALT_FILL_2
        kind = stats.get("kind", "other")

        values = [
            col,
            stats.get("dtype", ""),
            kind,
            stats.get("missing_count", 0),
            f"{stats.get('missing_pct', 0)}%",
            stats.get("unique_count", 0),
            f"{stats.get('unique_pct', 0)}%",
            stats.get("mean", "—") if kind == "numeric" else "—",
            stats.get("std", "—") if kind == "numeric" else "—",
            stats.get("min", "—") if kind == "numeric" else "—",
            stats.get("max", "—") if kind == "numeric" else "—",
            stats.get("median", "—") if kind == "numeric" else "—",
            stats.get("most_frequent", "—") if kind == "categorical" else "—",
            f"{stats.get('most_frequent_pct', '')}%" if kind == "categorical" else "—",
        ]
        for j, val in enumerate(values):
            cell = ws.cell(row=row, column=j + 2)
            cell.value = val
            cell.fill = fill
            cell.font = BODY_FONT
            cell.alignment = LEFT if j == 0 else CENTER
            cell.border = THIN_BORDER

    widths = {"B": 26, "C": 16, "D": 14, "E": 14, "F": 14, "G": 14, "H": 14,
              "I": 12, "J": 12, "K": 12, "L": 12, "M": 12, "N": 20, "O": 14}
    _set_col_widths(ws, widths)


def _sheet_correlations(wb: Workbook, profile: ProfileResult):
    """Correlation matrix sheet."""
    ws = wb.create_sheet("📈 Correlations")
    ws.sheet_view.showGridLines = False

    corr = profile.correlation_matrix
    if corr is None or corr.empty:
        ws["B2"] = "No correlation data (fewer than 2 numeric columns)."
        ws["B2"].font = MUTED_FONT
        return

    for row in ws.iter_rows(min_row=1, max_row=len(corr) + 5, min_col=1, max_col=len(corr) + 5):
        for cell in row:
            cell.fill = DARK_FILL

    cols = corr.columns.tolist()

    # Headers
    for c, col_name in enumerate(cols, 3):
        cell = ws.cell(row=2, column=c)
        cell.value = col_name
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER

    # Row labels + values
    for r_idx, row_col in enumerate(cols):
        ws.cell(row=3 + r_idx, column=2).value = row_col
        ws.cell(row=3 + r_idx, column=2).fill = HEADER_FILL
        ws.cell(row=3 + r_idx, column=2).font = HEADER_FONT
        ws.cell(row=3 + r_idx, column=2).alignment = LEFT

        for c_idx, col_col in enumerate(cols):
            val = corr.loc[row_col, col_col]
            cell = ws.cell(row=3 + r_idx, column=3 + c_idx)
            cell.value = round(val, 3)
            cell.alignment = CENTER
            cell.border = THIN_BORDER

            # Color: blue for positive, red for negative, white for near-zero
            if abs(val) > 0.75:
                fgc = ACCENT_PURPLE if val > 0 else "FF4444"
                cell.fill = PatternFill("solid", fgColor=fgc)
                cell.font = Font(name="Calibri", bold=True, color=TEXT_LIGHT, size=10)
            elif abs(val) > 0.5:
                fgc = "3D3A8C" if val > 0 else "8C2222"
                cell.fill = PatternFill("solid", fgColor=fgc)
                cell.font = BODY_FONT
            else:
                cell.fill = ALT_FILL_1
                cell.font = Font(name="Calibri", color=MUTED_BLUE, size=10)

    for c in range(2, len(cols) + 4):
        ws.column_dimensions[get_column_letter(c)].width = 16


def _sheet_insights(wb: Workbook, insights_markdown: str):
    """AI-generated insights sheet."""
    ws = wb.create_sheet("💡 AI Insights")
    ws.sheet_view.showGridLines = False

    for row in ws.iter_rows(min_row=1, max_row=200, min_col=1, max_col=10):
        for cell in row:
            cell.fill = DARK_FILL

    ws.merge_cells("B2:I2")
    ws["B2"] = "🤖 AI-Generated Business Insights"
    ws["B2"].font = TITLE_FONT
    ws["B2"].alignment = LEFT

    if not insights_markdown:
        ws["B4"] = "No insights available. Please run analysis with a Gemini API key."
        ws["B4"].font = MUTED_FONT
        return

    row_num = 4
    for line in insights_markdown.split("\n"):
        stripped = line.strip()
        if not stripped:
            row_num += 1
            continue

        cell = ws.cell(row=row_num, column=2)
        ws.merge_cells(f"B{row_num}:I{row_num}")

        if stripped.startswith("#"):
            cell.value = stripped.lstrip("#").strip()
            cell.font = Font(name="Calibri", bold=True, color=ACCENT_PURPLE, size=12)
            cell.fill = ALT_FILL_1
        elif stripped.startswith("•") or stripped.startswith("-") or stripped.startswith("*"):
            cell.value = "    " + stripped.lstrip("•-* ").strip()
            cell.font = BODY_FONT
            cell.fill = ALT_FILL_2
        elif stripped.startswith("**") and stripped.endswith("**"):
            cell.value = stripped.strip("*")
            cell.font = Font(name="Calibri", bold=True, color=TEXT_LIGHT, size=10)
            cell.fill = ALT_FILL_1
        else:
            cell.value = stripped.replace("**", "").replace("*", "")
            cell.font = BODY_FONT
            cell.fill = DARK_FILL

        cell.alignment = LEFT
        row_num += 1

    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 100
    for r in range(2, row_num + 1):
        ws.row_dimensions[r].height = 16
