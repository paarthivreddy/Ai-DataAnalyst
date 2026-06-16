"""
KPI detection and calculation engine.
"""

import re
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Optional
from config.settings import KPI_KEYWORDS


@dataclass
class KPICard:
    """A single KPI metric card."""
    name: str
    value: float
    formatted_value: str
    unit: str
    trend: str          # "up", "down", "flat"
    trend_icon: str     # "📈", "📉", "➡️"
    trend_color: str    # "green", "red", "gray"
    delta: Optional[float]
    delta_pct: Optional[float]
    description: str


class KPIEngine:
    """Auto-detects and computes KPIs from a DataFrame."""

    def compute(self, df: pd.DataFrame, max_kpis: int = 8) -> list[KPICard]:
        """
        Detect relevant numeric columns and compute KPI cards.
        Returns up to max_kpis ranked KPI cards.
        """
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if not numeric_cols:
            return []

        # Score columns by KPI relevance
        scored = [(col, self._score_column(col, df[col])) for col in numeric_cols]
        scored.sort(key=lambda x: x[1], reverse=True)
        top_cols = [col for col, _ in scored[:max_kpis]]

        cards = []
        for col in top_cols:
            card = self._build_card(col, df[col])
            if card:
                cards.append(card)
        return cards

    def _score_column(self, col_name: str, series: pd.Series) -> float:
        """Score a column by how likely it is a meaningful KPI."""
        score = 0.0
        col_lower = col_name.lower()

        # Keyword match
        for kw in KPI_KEYWORDS:
            if kw in col_lower:
                score += 10
                break

        # Prefer columns with many non-null values
        non_null_pct = series.notna().mean()
        score += non_null_pct * 5

        # Prefer columns with variance (not all same value)
        if series.std() > 0:
            score += 3

        # Penalize binary/boolean-like columns
        unique_vals = series.nunique()
        if unique_vals <= 2:
            score -= 5
        elif unique_vals > 100:
            score += 2

        return score

    def _build_card(self, col_name: str, series: pd.Series) -> Optional[KPICard]:
        """Build a KPICard for a given column."""
        clean = series.dropna()
        if len(clean) == 0:
            return None

        total = float(clean.sum())
        mean_val = float(clean.mean())

        # Use total if it looks like revenue/count, otherwise use mean
        is_count_like = any(kw in col_name.lower() for kw in ["count", "quantity", "units", "orders", "users", "sessions"])
        is_revenue_like = any(kw in col_name.lower() for kw in ["revenue", "sales", "profit", "income", "amount", "cost", "price", "value"])

        if is_revenue_like or is_count_like:
            display_val = total
            desc = f"Total {col_name.replace('_', ' ').title()}"
        else:
            display_val = mean_val
            desc = f"Average {col_name.replace('_', ' ').title()}"

        # Trend: compare first half vs second half of data
        trend, trend_icon, trend_color, delta, delta_pct = self._compute_trend(clean)

        return KPICard(
            name=col_name.replace("_", " ").title(),
            value=display_val,
            formatted_value=self._format_value(display_val),
            unit=self._detect_unit(col_name),
            trend=trend,
            trend_icon=trend_icon,
            trend_color=trend_color,
            delta=delta,
            delta_pct=delta_pct,
            description=desc,
        )

    def _compute_trend(self, series: pd.Series):
        """Compare first half vs second half to determine trend."""
        n = len(series)
        if n < 4:
            return "flat", "➡️", "gray", None, None

        first_half = series.iloc[: n // 2].mean()
        second_half = series.iloc[n // 2 :].mean()

        if first_half == 0:
            return "flat", "➡️", "gray", None, None

        delta = second_half - first_half
        delta_pct = round((delta / abs(first_half)) * 100, 1)

        if delta_pct > 2:
            return "up", "📈", "green", round(delta, 2), delta_pct
        elif delta_pct < -2:
            return "down", "📉", "red", round(delta, 2), delta_pct
        else:
            return "flat", "➡️", "gray", round(delta, 2), delta_pct

    @staticmethod
    def _format_value(val: float) -> str:
        """Format large numbers compactly."""
        if abs(val) >= 1_000_000_000:
            return f"{val / 1_000_000_000:.2f}B"
        elif abs(val) >= 1_000_000:
            return f"{val / 1_000_000:.2f}M"
        elif abs(val) >= 1_000:
            return f"{val / 1_000:.1f}K"
        elif val == int(val):
            return f"{int(val):,}"
        else:
            return f"{val:,.2f}"

    @staticmethod
    def _detect_unit(col_name: str) -> str:
        """Infer display unit from column name."""
        col_lower = col_name.lower()
        if any(k in col_lower for k in ["revenue", "sales", "profit", "income", "price", "cost", "amount", "value"]):
            return "$"
        elif any(k in col_lower for k in ["pct", "percent", "percentage", "rate", "ratio"]):
            return "%"
        return ""
