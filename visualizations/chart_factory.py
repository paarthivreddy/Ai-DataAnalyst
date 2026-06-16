"""
Dynamic Plotly chart factory with unified dark-mode styling.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from typing import Optional

from config.settings import CHART_COLORS, PLOTLY_TEMPLATE, CHART_FONT_COLOR, CHART_GRID_COLOR


def _apply_base_layout(fig: go.Figure, title: str = "") -> go.Figure:
    """Apply consistent dark-mode layout to any figure."""
    fig.update_layout(
        title={
            "text": title,
            "font": {"size": 16, "color": CHART_FONT_COLOR, "family": "Inter, sans-serif"},
            "x": 0.02,
            "xanchor": "left",
        },
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": CHART_FONT_COLOR, "family": "Inter, sans-serif"},
        margin={"t": 50, "b": 40, "l": 50, "r": 20},
        legend={
            "bgcolor": "rgba(255,255,255,0.04)",
            "bordercolor": "rgba(255,255,255,0.08)",
            "borderwidth": 1,
        },
        xaxis={
            "gridcolor": CHART_GRID_COLOR,
            "linecolor": "rgba(255,255,255,0.08)",
            "zerolinecolor": "rgba(255,255,255,0.05)",
        },
        yaxis={
            "gridcolor": CHART_GRID_COLOR,
            "linecolor": "rgba(255,255,255,0.08)",
            "zerolinecolor": "rgba(255,255,255,0.05)",
        },
        colorway=CHART_COLORS,
    )
    return fig


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: Optional[str] = None,
    title: str = "Bar Chart",
    top_n: int = 20,
) -> go.Figure:
    """Grouped or simple bar chart."""
    plot_df = df.copy()
    if len(plot_df) > top_n:
        plot_df = plot_df.nlargest(top_n, y) if pd.api.types.is_numeric_dtype(plot_df[y]) else plot_df.head(top_n)

    if color and color in plot_df.columns:
        fig = px.bar(plot_df, x=x, y=y, color=color, barmode="group",
                     color_discrete_sequence=CHART_COLORS)
    else:
        fig = go.Figure(go.Bar(
            x=plot_df[x],
            y=plot_df[y],
            marker=dict(
                color=CHART_COLORS[0],
                opacity=0.85,
                line=dict(color="rgba(255,255,255,0.1)", width=0.5),
            ),
        ))
    return _apply_base_layout(fig, title)


def line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: Optional[str] = None,
    title: str = "Line Chart",
) -> go.Figure:
    """Smooth line chart with fill."""
    if color and color in df.columns:
        fig = px.line(df, x=x, y=y, color=color, color_discrete_sequence=CHART_COLORS)
    else:
        fig = go.Figure(go.Scatter(
            x=df[x],
            y=df[y],
            mode="lines+markers",
            line=dict(color=CHART_COLORS[0], width=2.5),
            marker=dict(size=5, color=CHART_COLORS[1]),
            fill="tozeroy",
            fillcolor=f"rgba(108, 99, 255, 0.1)",
        ))
    return _apply_base_layout(fig, title)


def scatter_plot(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: Optional[str] = None,
    size: Optional[str] = None,
    title: str = "Scatter Plot",
) -> go.Figure:
    """Interactive scatter plot with optional sizing."""
    kwargs = dict(x=x, y=y, color_discrete_sequence=CHART_COLORS, opacity=0.75)
    if color and color in df.columns:
        kwargs["color"] = color
    if size and size in df.columns and pd.api.types.is_numeric_dtype(df[size]):
        kwargs["size"] = size
        kwargs["size_max"] = 20

    fig = px.scatter(df, **kwargs)
    fig.update_traces(marker=dict(line=dict(width=0.5, color="rgba(255,255,255,0.2)")))
    return _apply_base_layout(fig, title)


def histogram(
    df: pd.DataFrame,
    x: str,
    bins: int = 30,
    color: Optional[str] = None,
    title: str = "Histogram",
) -> go.Figure:
    """Distribution histogram with KDE line effect."""
    kwargs = dict(x=x, nbins=bins, color_discrete_sequence=CHART_COLORS, opacity=0.8)
    if color and color in df.columns:
        kwargs["color"] = color

    fig = px.histogram(df, **kwargs)
    fig.update_traces(marker_line=dict(width=0.5, color="rgba(255,255,255,0.15)"))
    return _apply_base_layout(fig, title)


def heatmap(
    corr_df: pd.DataFrame,
    title: str = "Correlation Heatmap",
) -> go.Figure:
    """Pearson correlation heatmap."""
    z = corr_df.values
    fig = go.Figure(go.Heatmap(
        z=z,
        x=corr_df.columns.tolist(),
        y=corr_df.columns.tolist(),
        colorscale=[
            [0.0, "#FF6B9D"],
            [0.5, "#1a1f35"],
            [1.0, "#6C63FF"],
        ],
        zmin=-1, zmax=1,
        text=np.round(z, 2),
        texttemplate="%{text}",
        textfont={"size": 10, "color": "white"},
        hovertemplate="<b>%{x}</b> × <b>%{y}</b><br>r = %{z:.3f}<extra></extra>",
        showscale=True,
        colorbar=dict(
            tickcolor=CHART_FONT_COLOR,
            tickfont=dict(color=CHART_FONT_COLOR),
        ),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": CHART_FONT_COLOR, "family": "Inter, sans-serif"},
        title={"text": title, "font": {"size": 16, "color": CHART_FONT_COLOR}, "x": 0.02},
        margin={"t": 50, "b": 10, "l": 10, "r": 10},
        xaxis=dict(tickangle=-30),
    )
    return fig


def pie_chart(
    df: pd.DataFrame,
    names: str,
    values: str,
    title: str = "Pie Chart",
    top_n: int = 10,
) -> go.Figure:
    """Donut-style pie chart with top-N categories."""
    agg = df.groupby(names)[values].sum().reset_index().nlargest(top_n, values)
    fig = go.Figure(go.Pie(
        labels=agg[names],
        values=agg[values],
        hole=0.45,
        marker=dict(
            colors=CHART_COLORS[:len(agg)],
            line=dict(color="rgba(0,0,0,0.3)", width=1.5),
        ),
        textinfo="label+percent",
        textfont=dict(size=12, color="white"),
        hovertemplate="<b>%{label}</b><br>Value: %{value:,.2f}<br>Share: %{percent}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": CHART_FONT_COLOR, "family": "Inter, sans-serif"},
        title={"text": title, "font": {"size": 16, "color": CHART_FONT_COLOR}, "x": 0.02},
        margin={"t": 50, "b": 20, "l": 20, "r": 20},
        legend={"bgcolor": "rgba(255,255,255,0.04)", "bordercolor": "rgba(255,255,255,0.08)"},
    )
    return fig


def box_plot(
    df: pd.DataFrame,
    x: Optional[str],
    y: str,
    title: str = "Box Plot",
) -> go.Figure:
    """Box plot for outlier visualization."""
    kwargs = dict(y=y, color_discrete_sequence=CHART_COLORS)
    if x and x in df.columns:
        kwargs["x"] = x
    fig = px.box(df, **kwargs)
    fig.update_traces(
        marker=dict(color=CHART_COLORS[1], size=4, opacity=0.6),
        line=dict(color=CHART_COLORS[0]),
    )
    return _apply_base_layout(fig, title)


def area_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: Optional[str] = None,
    title: str = "Area Chart",
) -> go.Figure:
    """Stacked area chart."""
    if color and color in df.columns:
        fig = px.area(df, x=x, y=y, color=color, color_discrete_sequence=CHART_COLORS)
    else:
        fig = go.Figure(go.Scatter(
            x=df[x], y=df[y],
            fill="tozeroy",
            mode="lines",
            line=dict(color=CHART_COLORS[0], width=2),
            fillcolor="rgba(108, 99, 255, 0.18)",
        ))
    return _apply_base_layout(fig, title)
