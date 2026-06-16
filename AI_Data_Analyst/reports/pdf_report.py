"""
reports/pdf_report.py
=====================
ReportLab PDF report generator.
Produces a professional multi-section PDF with KPIs,
dataset profile, insights, and downloadable output.
"""

import io
from datetime import datetime
from typing import Optional

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus import KeepTogether


# ── Color Palette ──────────────────────────────────────────────────────────────
PRIMARY = colors.HexColor("#6C63FF")
SECONDARY = colors.HexColor("#00D4AA")
ACCENT = colors.HexColor("#FF6B9D")
DARK_BG = colors.HexColor("#0F1128")
LIGHT_BG = colors.HexColor("#1A1D3A")
TEXT_MAIN = colors.HexColor("#E0E6F1")
TEXT_MUTED = colors.HexColor("#8C9BB9")
WHITE = colors.white
TABLE_HEADER_BG = colors.HexColor("#6C63FF")
TABLE_ROW_ALT = colors.HexColor("#1A1D3A")
TABLE_ROW_MAIN = colors.HexColor("#0F1128")


# ── Styles ─────────────────────────────────────────────────────────────────────
def _get_styles():
    base = getSampleStyleSheet()
    styles = {
        "cover_title": ParagraphStyle(
            "cover_title",
            fontSize=28,
            leading=36,
            textColor=WHITE,
            fontName="Helvetica-Bold",
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "cover_subtitle": ParagraphStyle(
            "cover_subtitle",
            fontSize=14,
            leading=20,
            textColor=colors.HexColor("#A0B0D0"),
            fontName="Helvetica",
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "section_header": ParagraphStyle(
            "section_header",
            fontSize=16,
            leading=22,
            textColor=colors.HexColor("#6C63FF"),
            fontName="Helvetica-Bold",
            spaceBefore=18,
            spaceAfter=8,
            borderPad=4,
        ),
        "body": ParagraphStyle(
            "body",
            fontSize=10,
            leading=16,
            textColor=colors.HexColor("#C0CCE0"),
            fontName="Helvetica",
            spaceAfter=4,
        ),
        "body_bold": ParagraphStyle(
            "body_bold",
            fontSize=10,
            leading=16,
            textColor=WHITE,
            fontName="Helvetica-Bold",
            spaceAfter=4,
        ),
        "label": ParagraphStyle(
            "label",
            fontSize=9,
            leading=14,
            textColor=colors.HexColor("#8C9BB9"),
            fontName="Helvetica",
        ),
        "value": ParagraphStyle(
            "value",
            fontSize=11,
            leading=16,
            textColor=WHITE,
            fontName="Helvetica-Bold",
        ),
        "insight_bullet": ParagraphStyle(
            "insight_bullet",
            fontSize=10,
            leading=16,
            textColor=colors.HexColor("#C8D6EF"),
            fontName="Helvetica",
            leftIndent=14,
            spaceAfter=6,
        ),
        "footer": ParagraphStyle(
            "footer",
            fontSize=8,
            leading=12,
            textColor=colors.HexColor("#556080"),
            fontName="Helvetica",
            alignment=TA_CENTER,
        ),
    }
    return styles


def _table_style(header_bg=TABLE_HEADER_BG) -> TableStyle:
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [TABLE_ROW_MAIN, TABLE_ROW_ALT]),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#C8D6EF")),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#2A2D50")),
        ("ROWHEIGHT", (0, 0), (-1, -1), 20),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ])


# ── Section Builders ───────────────────────────────────────────────────────────
def _cover_page(styles, info, summary_text: str) -> list:
    """Build the PDF cover page."""
    elements = []
    elements.append(Spacer(1, 2 * cm))

    # Gradient title block (simulated with colored rectangles)
    elements.append(
        Paragraph("🤖 AI Data Analyst Report", styles["cover_title"])
    )
    elements.append(Spacer(1, 0.4 * cm))
    elements.append(
        Paragraph(f"Dataset: <b>{info.filename}</b>", styles["cover_subtitle"])
    )
    elements.append(
        Paragraph(
            f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}",
            styles["cover_subtitle"],
        )
    )
    elements.append(Spacer(1, 0.8 * cm))
    elements.append(HRFlowable(width="100%", thickness=1, color=PRIMARY))
    elements.append(Spacer(1, 0.6 * cm))

    # Summary
    elements.append(Paragraph("Executive Summary", styles["section_header"]))
    elements.append(Paragraph(summary_text or "No summary available.", styles["body"]))
    elements.append(Spacer(1, 0.5 * cm))

    # Quick stats table
    kpi_data = [
        ["Metric", "Value"],
        ["Total Records", f"{info.num_rows:,}"],
        ["Total Columns", str(info.num_cols)],
        ["Numeric Features", str(len(info.numeric_cols))],
        ["Categorical Features", str(len(info.categorical_cols))],
        ["Missing Values", f"{sum(info.missing_values.values()):,}"],
        ["Duplicate Rows", f"{info.duplicate_rows:,}"],
        ["File Size", f"{info.file_size_mb} MB"],
    ]
    t = Table(kpi_data, colWidths=[9 * cm, 7 * cm])
    t.setStyle(_table_style())
    elements.append(t)

    elements.append(PageBreak())
    return elements


def _data_profile_section(styles, profile: dict) -> list:
    """Dataset profile section: missing values + numeric stats."""
    elements = [
        Paragraph("📊 Dataset Profile", styles["section_header"]),
        HRFlowable(width="100%", thickness=0.5, color=PRIMARY),
        Spacer(1, 0.3 * cm),
    ]

    # Quality score
    score = profile.get("quality_score", 0)
    breakdown = profile.get("quality_breakdown", {})
    elements.append(Paragraph(f"Data Quality Score: <b>{score}/100</b>", styles["body_bold"]))
    for dim, val in breakdown.items():
        elements.append(Paragraph(f"• {dim}: {val}/100 pts", styles["body"]))
    elements.append(Spacer(1, 0.4 * cm))

    # Missing values table
    missing = profile.get("missing", {}).get("counts", {})
    if missing:
        elements.append(Paragraph("Missing Values", styles["body_bold"]))
        rows = [["Column", "Missing Count", "Missing %"]]
        pct_map = profile.get("missing", {}).get("pct", {})
        for col, cnt in list(missing.items())[:20]:
            rows.append([col, str(cnt), f"{pct_map.get(col, 0):.1f}%"])
        t = Table(rows, colWidths=[9 * cm, 4.5 * cm, 4.5 * cm])
        t.setStyle(_table_style(colors.HexColor("#FF6B9D")))
        elements.append(t)
        elements.append(Spacer(1, 0.4 * cm))

    # Numeric stats table
    num_stats = profile.get("numeric_stats", {})
    if num_stats:
        elements.append(Paragraph("Numeric Column Statistics", styles["body_bold"]))
        rows = [["Column", "Mean", "Std", "Min", "Median", "Max"]]
        for col, s in list(num_stats.items())[:15]:
            rows.append([
                col,
                f"{s['mean']:,.2f}",
                f"{s['std']:,.2f}",
                f"{s['min']:,.2f}",
                f"{s['median']:,.2f}",
                f"{s['max']:,.2f}",
            ])
        t = Table(rows, colWidths=[5 * cm, 3 * cm, 3 * cm, 3 * cm, 3 * cm, 3 * cm])
        t.setStyle(_table_style())
        elements.append(t)

    elements.append(PageBreak())
    return elements


def _insights_section(styles, insights_text: str) -> list:
    """Render AI insights as formatted paragraphs."""
    elements = [
        Paragraph("💡 AI-Generated Business Insights", styles["section_header"]),
        HRFlowable(width="100%", thickness=0.5, color=SECONDARY),
        Spacer(1, 0.3 * cm),
    ]
    if not insights_text:
        elements.append(Paragraph("No insights generated.", styles["body"]))
        return elements

    for line in insights_text.split("\n"):
        line = line.strip()
        if not line:
            elements.append(Spacer(1, 0.2 * cm))
        elif line.startswith("## ") or line.startswith("# "):
            elements.append(Paragraph(line.lstrip("# "), styles["section_header"]))
        elif line.startswith("- ") or line.startswith("• "):
            # Clean markdown bold
            text = line[2:].replace("**", "")
            elements.append(Paragraph(f"• {text}", styles["insight_bullet"]))
        else:
            elements.append(Paragraph(line.replace("**", ""), styles["body"]))

    elements.append(PageBreak())
    return elements


def _data_preview_section(styles, df: pd.DataFrame) -> list:
    """First 20 rows of the dataset as a table."""
    elements = [
        Paragraph("📋 Data Preview (First 20 Rows)", styles["section_header"]),
        HRFlowable(width="100%", thickness=0.5, color=PRIMARY),
        Spacer(1, 0.3 * cm),
    ]
    preview = df.head(20)
    cols = preview.columns.tolist()[:10]  # Max 10 columns for PDF width
    preview = preview[cols]

    rows = [cols]
    for _, row in preview.iterrows():
        rows.append([str(v)[:20] for v in row.values])

    col_width = 19 * cm / len(cols)
    t = Table(rows, colWidths=[col_width] * len(cols))
    t.setStyle(_table_style())
    elements.append(t)
    return elements


# ── Main PDF Generator ─────────────────────────────────────────────────────────
def generate_pdf(
    df: pd.DataFrame,
    info,
    profile: dict,
    insights_text: str = "",
    summary_text: str = "",
) -> bytes:
    """
    Generate a complete PDF report.

    Args:
        df:            Dataset DataFrame.
        info:          DatasetInfo object from loader.
        profile:       Profile dict from profiling.
        insights_text: Markdown insights string.
        summary_text:  Executive summary string.

    Returns:
        PDF file as bytes (ready for st.download_button).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )
    styles = _get_styles()
    story = []

    # Build sections
    story.extend(_cover_page(styles, info, summary_text))
    story.extend(_data_profile_section(styles, profile))
    if insights_text:
        story.extend(_insights_section(styles, insights_text))
    story.extend(_data_preview_section(styles, df))

    # Footer note
    story.append(Spacer(1, 1 * cm))
    story.append(
        Paragraph(
            "Generated by AI Data Analyst Agent · Powered by Google Gemini",
            styles["footer"],
        )
    )

    doc.build(story)
    return buffer.getvalue()
