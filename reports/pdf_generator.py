"""
PDF report generator using FPDF2.
"""

import io
import os
import tempfile
from datetime import datetime
from fpdf import FPDF
from typing import Optional
import plotly.graph_objects as go

from config.settings import PDF_ACCENT_COLOR, PDF_BG_COLOR, PDF_TEXT_COLOR
from core.kpi_engine import KPICard
from core.data_profiler import ProfileResult


class PDFReportGenerator(FPDF):
    """Custom FPDF class for AI Data Analyst reports."""

    ACCENT = PDF_ACCENT_COLOR       # (108, 99, 255)
    DARK_BG = (26, 31, 50)
    CARD_BG = (30, 36, 58)
    TEXT = (224, 230, 241)
    MUTED = (140, 155, 185)

    def header(self):
        """Page header with gradient-like top bar."""
        self.set_fill_color(*self.ACCENT)
        self.rect(0, 0, 210, 8, "F")
        self.set_fill_color(*self.DARK_BG)
        self.rect(0, 8, 210, 289, "F")

    def footer(self):
        """Page footer with page number."""
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*self.MUTED)
        self.cell(0, 10, f"AI Data Analyst Agent  |  Page {self.page_no()}", align="C")

    def chapter_title(self, title: str):
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(*self.ACCENT)
        self.ln(6)
        self.cell(0, 8, title, ln=True)
        self.set_draw_color(*self.ACCENT)
        self.set_line_width(0.4)
        self.line(self.get_x(), self.get_y(), self.get_x() + 190, self.get_y())
        self.ln(4)

    def body_text(self, text: str):
        self.set_font("Helvetica", size=10)
        self.set_text_color(*self.TEXT)
        self.multi_cell(0, 5, text)
        self.ln(2)

    def bullet(self, text: str):
        self.set_font("Helvetica", size=10)
        self.set_text_color(*self.TEXT)
        self.set_x(self.get_x() + 4)
        self.multi_cell(0, 5, f"• {text}")


def generate_pdf(
    filename: str,
    profile: ProfileResult,
    kpi_cards: list[KPICard],
    insights_markdown: str,
    exec_summary: str,
    charts: Optional[list] = None,
) -> bytes:
    """
    Generate a complete PDF report and return the bytes.
    """
    pdf = PDFReportGenerator(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # ─── Cover Page ────────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(*pdf.ACCENT)
    pdf.ln(20)
    pdf.cell(0, 14, "AI Data Analyst", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*pdf.TEXT)
    pdf.cell(0, 10, "Intelligence Report", ln=True, align="C")
    pdf.ln(8)

    pdf.set_font("Helvetica", size=12)
    pdf.set_text_color(*pdf.MUTED)
    pdf.cell(0, 7, f"Dataset: {filename}", ln=True, align="C")
    pdf.cell(0, 7, f"Generated: {datetime.now().strftime('%B %d, %Y  %H:%M')}", ln=True, align="C")
    pdf.ln(10)

    # Data quality badge
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*pdf.ACCENT)
    pdf.cell(0, 8, f"Data Quality Score: {profile.quality_score}/100  (Grade {profile.quality_grade})", ln=True, align="C")
    pdf.ln(6)

    # Dataset stats summary
    pdf.set_fill_color(*pdf.CARD_BG)
    pdf.rect(15, pdf.get_y(), 180, 28, "F")
    pdf.set_y(pdf.get_y() + 5)
    pdf.set_font("Helvetica", size=10)
    pdf.set_text_color(*pdf.TEXT)
    pdf.cell(0, 6, f"   Rows: {profile.num_rows:,}    |    Columns: {profile.num_cols}    |    Missing: {profile.missing_pct}%    |    Duplicates: {profile.duplicate_rows:,}", ln=True, align="C")
    pdf.cell(0, 6, f"   Numeric Columns: {len(profile.numeric_cols)}    |    Categorical: {len(profile.categorical_cols)}    |    Memory: {profile.memory_usage_mb} MB", ln=True, align="C")
    pdf.ln(15)

    # ─── Executive Summary ─────────────────────────────────────────────────────
    pdf.chapter_title("📋 Executive Summary")
    if exec_summary:
        clean_summary = exec_summary.replace("**", "").replace("*", "").replace("#", "")
        pdf.body_text(clean_summary)

    # ─── KPI Cards ────────────────────────────────────────────────────────────
    pdf.chapter_title("📊 Key Performance Indicators")
    if kpi_cards:
        col_w = 60
        x_positions = [15, 80, 145]
        row_h = 26

        for i, kpi in enumerate(kpi_cards[:9]):
            col_idx = i % 3
            if col_idx == 0 and i > 0:
                pdf.ln(row_h + 4)

            x_pos = x_positions[col_idx]
            y_pos = pdf.get_y()

            # Card background
            pdf.set_fill_color(*pdf.CARD_BG)
            pdf.rect(x_pos, y_pos, col_w - 5, row_h, "F")

            # Accent left strip
            pdf.set_fill_color(*pdf.ACCENT)
            pdf.rect(x_pos, y_pos, 2, row_h, "F")

            # KPI name
            pdf.set_xy(x_pos + 5, y_pos + 3)
            pdf.set_font("Helvetica", size=8)
            pdf.set_text_color(*pdf.MUTED)
            pdf.cell(col_w - 10, 5, kpi.name[:22], ln=False)

            # KPI value
            pdf.set_xy(x_pos + 5, y_pos + 10)
            pdf.set_font("Helvetica", "B", 13)
            color = (0, 212, 170) if kpi.trend == "up" else (255, 107, 107) if kpi.trend == "down" else pdf.TEXT
            pdf.set_text_color(*color)
            display = f"{kpi.unit}{kpi.formatted_value}" if kpi.unit == "$" else f"{kpi.formatted_value}{kpi.unit}"
            pdf.cell(col_w - 10, 7, display, ln=False)

            # Trend
            pdf.set_xy(x_pos + 5, y_pos + 19)
            pdf.set_font("Helvetica", size=8)
            pdf.set_text_color(*pdf.MUTED)
            trend_txt = f"{kpi.trend_icon} {kpi.delta_pct:+.1f}%" if kpi.delta_pct is not None else kpi.trend_icon
            pdf.cell(col_w - 10, 4, trend_txt, ln=False)

            if col_idx == 2:
                pdf.ln(row_h + 4)

        pdf.ln(row_h + 8)
    else:
        pdf.body_text("No KPI metrics were detected in this dataset.")

    # ─── AI Insights ──────────────────────────────────────────────────────────
    pdf.add_page()
    pdf.chapter_title("🤖 AI-Generated Insights")
    if insights_markdown:
        # Clean markdown to plain text
        clean = (
            insights_markdown
            .replace("**", "")
            .replace("*", "")
            .replace("###", "")
            .replace("##", "")
            .replace("#", "")
        )
        for line in clean.split("\n"):
            stripped = line.strip()
            if not stripped:
                pdf.ln(2)
            elif stripped.startswith("•") or stripped.startswith("-"):
                pdf.bullet(stripped.lstrip("•- "))
            else:
                pdf.body_text(stripped)

    # ─── Data Profile ─────────────────────────────────────────────────────────
    pdf.add_page()
    pdf.chapter_title("🔍 Dataset Profile")

    # Column table
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(*pdf.ACCENT)
    pdf.set_text_color(255, 255, 255)
    col_headers = ["Column", "Type", "Missing %", "Unique", "Mean / Top Value"]
    col_widths = [52, 25, 25, 20, 65]
    for hdr, w in zip(col_headers, col_widths):
        pdf.cell(w, 7, hdr, border=0, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", size=8)
    for i, (col, stats) in enumerate(profile.column_profiles.items()):
        bg = pdf.CARD_BG if i % 2 == 0 else (35, 42, 65)
        pdf.set_fill_color(*bg)
        pdf.set_text_color(*pdf.TEXT)

        kind = stats.get("kind", "other")
        if kind == "numeric":
            extra = f"{stats.get('mean', 'N/A')}"
        elif kind == "categorical":
            top = list(stats.get("top_values", {}).keys())
            extra = top[0] if top else "N/A"
        else:
            extra = "—"

        row = [
            col[:28],
            str(stats.get("dtype", ""))[:14],
            f"{stats.get('missing_pct', 0)}%",
            str(stats.get("unique_count", 0)),
            str(extra)[:30],
        ]
        for val, w in zip(row, col_widths):
            pdf.cell(w, 6, str(val), border=0, fill=True)
        pdf.ln()

    # ─── Footer info ──────────────────────────────────────────────────────────
    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(*pdf.MUTED)
    pdf.cell(0, 6, "Generated by AI Data Analyst Agent  |  Powered by Google Gemini + LangChain", align="C", ln=True)

    return bytes(pdf.output())
