"""
Auto-visualization engine — automatically generates best charts for any dataset.
"""

import pandas as pd
import plotly.graph_objects as go
from typing import Optional
from dataclasses import dataclass

import visualizations.chart_factory as cf


@dataclass
class AutoChart:
    """A generated chart with metadata."""
    figure: go.Figure
    title: str
    chart_type: str
    description: str


class AutoViz:
    """
    Automatically generates the most insightful visualizations
    for a given DataFrame without requiring user configuration.
    """

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.numeric_cols = df.select_dtypes(include="number").columns.tolist()
        self.categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        self.datetime_cols = df.select_dtypes(include=["datetime"]).columns.tolist()

    def generate(self, max_charts: int = 6) -> list[AutoChart]:
        """Generate up to max_charts auto-selected charts."""
        charts = []

        # 1. Distribution of top numeric column
        if self.numeric_cols:
            top_num = self.numeric_cols[0]
            fig = cf.histogram(self.df, x=top_num, title=f"Distribution of {top_num}")
            charts.append(AutoChart(
                figure=fig,
                title=f"Distribution: {top_num}",
                chart_type="histogram",
                description=f"Frequency distribution of {top_num} values.",
            ))

        # 2. Correlation heatmap (if multiple numeric cols)
        if len(self.numeric_cols) >= 3:
            corr_df = self.df[self.numeric_cols].corr()
            fig = cf.heatmap(corr_df, title="Correlation Matrix")
            charts.append(AutoChart(
                figure=fig,
                title="Correlation Matrix",
                chart_type="heatmap",
                description="Pearson correlation between all numeric columns.",
            ))

        # 3. Top categorical bar chart
        if self.categorical_cols and self.numeric_cols:
            cat = self.categorical_cols[0]
            num = self.numeric_cols[0]
            agg = self.df.groupby(cat)[num].sum().reset_index().nlargest(15, num)
            fig = cf.bar_chart(agg, x=cat, y=num,
                               title=f"Total {num} by {cat}")
            charts.append(AutoChart(
                figure=fig,
                title=f"{num} by {cat}",
                chart_type="bar",
                description=f"Total {num} grouped by {cat} (top 15).",
            ))

        # 4. Scatter plot (top 2 numeric cols)
        if len(self.numeric_cols) >= 2:
            x_col, y_col = self.numeric_cols[0], self.numeric_cols[1]
            color = self.categorical_cols[0] if self.categorical_cols else None
            fig = cf.scatter_plot(
                self.df.sample(min(500, len(self.df))),
                x=x_col, y=y_col, color=color,
                title=f"{x_col} vs {y_col}",
            )
            charts.append(AutoChart(
                figure=fig,
                title=f"Scatter: {x_col} vs {y_col}",
                chart_type="scatter",
                description=f"Relationship between {x_col} and {y_col}.",
            ))

        # 5. Pie chart of top categorical column
        if self.categorical_cols and self.numeric_cols:
            cat = self.categorical_cols[0]
            num = self.numeric_cols[0]
            if self.df[cat].nunique() <= 15:
                fig = cf.pie_chart(self.df, names=cat, values=num,
                                   title=f"{num} Share by {cat}")
                charts.append(AutoChart(
                    figure=fig,
                    title=f"Share: {cat}",
                    chart_type="pie",
                    description=f"Proportional breakdown of {num} by {cat}.",
                ))

        # 6. Box plot for outlier detection
        if self.numeric_cols:
            target_num = self.numeric_cols[0]
            x_col = self.categorical_cols[0] if self.categorical_cols and self.df[self.categorical_cols[0]].nunique() <= 10 else None
            fig = cf.box_plot(self.df, x=x_col, y=target_num,
                              title=f"Outlier Analysis: {target_num}")
            charts.append(AutoChart(
                figure=fig,
                title=f"Box Plot: {target_num}",
                chart_type="box",
                description=f"Statistical spread and outliers for {target_num}.",
            ))

        return charts[:max_charts]

    def chart_from_ai_suggestion(self, suggestion: dict) -> Optional[go.Figure]:
        """
        Build a chart from an AI-suggested configuration dict.
        Expected keys: chart_type, x_column, y_column, color_column, title
        """
        chart_type = suggestion.get("chart_type", "bar")
        x = suggestion.get("x_column")
        y = suggestion.get("y_column")
        color = suggestion.get("color_column")
        title = suggestion.get("title", "Chart")

        # Validate columns exist
        def valid(col):
            return col and col in self.df.columns

        try:
            if chart_type == "bar" and valid(x) and valid(y):
                return cf.bar_chart(self.df, x=x, y=y, color=color if valid(color) else None, title=title)
            elif chart_type == "line" and valid(x) and valid(y):
                return cf.line_chart(self.df, x=x, y=y, color=color if valid(color) else None, title=title)
            elif chart_type == "scatter" and valid(x) and valid(y):
                return cf.scatter_plot(self.df, x=x, y=y, color=color if valid(color) else None, title=title)
            elif chart_type == "histogram" and valid(x):
                return cf.histogram(self.df, x=x, title=title)
            elif chart_type == "pie" and valid(x) and valid(y):
                return cf.pie_chart(self.df, names=x, values=y, title=title)
            elif chart_type == "heatmap":
                corr = self.df[self.numeric_cols].corr()
                return cf.heatmap(corr, title=title)
            elif chart_type == "box" and valid(y):
                return cf.box_plot(self.df, x=x if valid(x) else None, y=y, title=title)
            elif chart_type == "area" and valid(x) and valid(y):
                return cf.area_chart(self.df, x=x, y=y, color=color if valid(color) else None, title=title)
            else:
                # Fallback: histogram of first numeric col
                if self.numeric_cols:
                    return cf.histogram(self.df, x=self.numeric_cols[0], title=title)
        except Exception:
            pass
        return None
