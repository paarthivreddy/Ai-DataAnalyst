"""
Application-wide configuration and settings.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── App Metadata ─────────────────────────────────────────────────────────────
APP_NAME = "AI Data Analyst Agent"
APP_VERSION = "1.0.0"
APP_ICON = "🤖"
APP_DESCRIPTION = "Upload your data and chat with it using AI"

# ─── File Settings ─────────────────────────────────────────────────────────────
SUPPORTED_EXTENSIONS = [".csv", ".xlsx", ".xls"]
MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# ─── Gemini / AI Settings ──────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-1.5-pro"
GEMINI_TEMPERATURE = 0.3
GEMINI_MAX_TOKENS = 8192
CONTEXT_SAMPLE_ROWS = 5  # Rows of data sent to AI for context

# ─── Visualization Settings ────────────────────────────────────────────────────
CHART_COLORS = [
    "#6C63FF",  # Purple
    "#00D4AA",  # Teal
    "#FF6B9D",  # Pink
    "#FFB347",  # Orange
    "#4ECDC4",  # Cyan
    "#45B7D1",  # Sky Blue
    "#96CEB4",  # Sage
    "#DDA0DD",  # Plum
    "#F7DC6F",  # Yellow
    "#82E0AA",  # Green
]

CHART_BG_COLOR = "rgba(15, 17, 26, 0)"
CHART_PAPER_BG = "rgba(15, 17, 26, 0)"
CHART_FONT_COLOR = "#E0E6F1"
CHART_GRID_COLOR = "rgba(255,255,255,0.06)"
CHART_FONT_FAMILY = "Inter, sans-serif"

PLOTLY_TEMPLATE = {
    "layout": {
        "paper_bgcolor": CHART_PAPER_BG,
        "plot_bgcolor": CHART_BG_COLOR,
        "font": {"color": CHART_FONT_COLOR, "family": CHART_FONT_FAMILY},
        "xaxis": {
            "gridcolor": CHART_GRID_COLOR,
            "linecolor": "rgba(255,255,255,0.1)",
            "zerolinecolor": "rgba(255,255,255,0.08)",
        },
        "yaxis": {
            "gridcolor": CHART_GRID_COLOR,
            "linecolor": "rgba(255,255,255,0.1)",
            "zerolinecolor": "rgba(255,255,255,0.08)",
        },
        "colorway": CHART_COLORS,
        "legend": {
            "bgcolor": "rgba(255,255,255,0.05)",
            "bordercolor": "rgba(255,255,255,0.1)",
        },
    }
}

# ─── KPI Settings ──────────────────────────────────────────────────────────────
KPI_KEYWORDS = [
    "revenue", "sales", "profit", "loss", "income", "cost", "price",
    "total", "amount", "value", "count", "quantity", "units", "orders",
    "customers", "users", "sessions", "visits", "clicks", "conversions",
    "rate", "percentage", "score", "rating", "growth", "margin",
]

# ─── Report Settings ───────────────────────────────────────────────────────────
PDF_FONT = "Helvetica"
PDF_TITLE_SIZE = 24
PDF_HEADING_SIZE = 16
PDF_BODY_SIZE = 11
PDF_ACCENT_COLOR = (108, 99, 255)  # Purple RGB
PDF_BG_COLOR = (15, 17, 26)       # Dark BG RGB
PDF_TEXT_COLOR = (224, 230, 241)  # Light text RGB
