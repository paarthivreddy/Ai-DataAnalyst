"""
Business insight generation engine using Gemini AI.
"""

import pandas as pd
from dataclasses import dataclass, field
from typing import Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from config.settings import GEMINI_MODEL, GEMINI_TEMPERATURE
from ai.prompt_templates import INSIGHT_GENERATION_PROMPT
from core.data_profiler import ProfileResult


@dataclass
class InsightReport:
    """Structured container for AI-generated business insights."""
    raw_markdown: str
    key_findings: list[str] = field(default_factory=list)
    opportunities: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


class InsightEngine:
    """Generates AI-powered business insights from dataset profiles."""

    def __init__(self, api_key: str):
        self.llm = ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=api_key,
            temperature=GEMINI_TEMPERATURE,
            max_output_tokens=4096,
        )

    def generate(self, df: pd.DataFrame, profile: ProfileResult, filename: str = "dataset") -> InsightReport:
        """
        Generate comprehensive business insights for a dataset.
        Returns an InsightReport with raw markdown and parsed sections.
        """
        stats_summary = self._build_stats_summary(df, profile)
        correlation_highlights = self._build_correlation_highlights(profile)
        outlier_info = self._build_outlier_info(profile)

        prompt = INSIGHT_GENERATION_PROMPT.format(
            filename=filename,
            num_rows=profile.num_rows,
            num_cols=profile.num_cols,
            columns=", ".join(profile.column_profiles.keys()),
            stats_summary=stats_summary,
            correlation_highlights=correlation_highlights,
            outlier_info=outlier_info,
        )

        try:
            response = self.llm.invoke([
                SystemMessage(content="You are a senior business intelligence analyst generating insights."),
                HumanMessage(content=prompt),
            ])
            raw_md = response.content
            return InsightReport(
                raw_markdown=raw_md,
                key_findings=self._extract_section(raw_md, "Key Findings"),
                opportunities=self._extract_section(raw_md, "Revenue"),
                risks=self._extract_section(raw_md, "Anomalies"),
                recommendations=self._extract_section(raw_md, "Recommendations"),
            )
        except Exception as e:
            fallback = f"⚠️ Insight generation failed: {str(e)}"
            return InsightReport(raw_markdown=fallback)

    def _build_stats_summary(self, df: pd.DataFrame, profile: ProfileResult) -> str:
        """Build a readable stats summary from profile."""
        lines = []
        for col, stats in profile.column_profiles.items():
            if stats["kind"] == "numeric":
                lines.append(
                    f"• {col}: mean={stats.get('mean')}, std={stats.get('std')}, "
                    f"min={stats.get('min')}, max={stats.get('max')}, "
                    f"missing={stats.get('missing_pct')}%"
                )
            elif stats["kind"] == "categorical":
                top = list(stats.get("top_values", {}).keys())[:3]
                lines.append(
                    f"• {col}: {stats.get('unique_count')} unique values, top: {', '.join(map(str, top))}, "
                    f"missing={stats.get('missing_pct')}%"
                )
        return "\n".join(lines) if lines else "No statistics available."

    def _build_correlation_highlights(self, profile: ProfileResult) -> str:
        """Extract top correlations from the correlation matrix."""
        corr = profile.correlation_matrix
        if corr is None or corr.empty:
            return "No correlation data available."

        pairs = []
        cols = corr.columns.tolist()
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                val = corr.iloc[i, j]
                if abs(val) >= 0.5:
                    pairs.append((cols[i], cols[j], round(val, 3)))

        pairs.sort(key=lambda x: abs(x[2]), reverse=True)
        if not pairs:
            return "No significant correlations found (|r| < 0.5)."

        lines = []
        for c1, c2, r in pairs[:5]:
            direction = "positive" if r > 0 else "negative"
            strength = "strong" if abs(r) > 0.75 else "moderate"
            lines.append(f"• {c1} ↔ {c2}: {strength} {direction} correlation (r={r})")
        return "\n".join(lines)

    def _build_outlier_info(self, profile: ProfileResult) -> str:
        """Summarize outlier detection results."""
        outliers = profile.outlier_summary
        if not outliers:
            return "No significant outliers detected."
        lines = []
        for col, info in outliers.items():
            lines.append(f"• {col}: {info['count']} outliers ({info['pct']}% of values)")
        return "\n".join(lines)

    def _extract_section(self, markdown: str, section_keyword: str) -> list[str]:
        """Extract bullet points from a markdown section matching a keyword."""
        lines = markdown.split("\n")
        in_section = False
        bullets = []
        for line in lines:
            if section_keyword.lower() in line.lower() and line.startswith("#"):
                in_section = True
                continue
            if in_section:
                if line.startswith("#") and section_keyword.lower() not in line.lower():
                    break
                stripped = line.strip()
                if stripped.startswith("- ") or stripped.startswith("• ") or stripped.startswith("* "):
                    bullets.append(stripped.lstrip("-•* ").strip())
        return bullets
