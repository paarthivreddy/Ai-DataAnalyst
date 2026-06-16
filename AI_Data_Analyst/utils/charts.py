"""
utils/charts.py
===============
Plotly chart factory — Light theme, industry-standard styling.
Fixes all deprecated properties (titlefont → title.font).
"""

from typing import Optional, List
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px


# ── Light theme design tokens ──────────────────────────────────────────────────
PALETTE = [
    "#6C63FF", "#00B894", "#FF6B6B", "#F9CA24",
    "#4ECDC4", "#A29BFE", "#FD79A8", "#FDCB6E",
    "#00CEC9", "#74B9FF",
]

BG         = "#FFFFFF"
PAPER_BG   = "#FFFFFF"
GRID_COLOR = "#F0F2F8"
FONT_COLOR = "#4A5568"
AXIS_COLOR = "#E2E8F0"
FONT_FAMILY = "Inter, system-ui, sans-serif"

_BASE_LAYOUT = dict(
    paper_bgcolor=PAPER_BG,
    plot_bgcolor=BG,
    font=dict(color=FONT_COLOR, family=FONT_FAMILY, size=12),
    margin=dict(l=50, r=30, t=55, b=45),
    legend=dict(
        bgcolor="rgba(255,255,255,0.9)",
        bordercolor=AXIS_COLOR,
        borderwidth=1,
        font=dict(size=11),
    ),
    hoverlabel=dict(
        bgcolor="#2D3748",
        bordercolor="#4A5568",
        font=dict(color="#FFFFFF", size=12),
    ),
)

_AXIS_STYLE = dict(
    gridcolor=GRID_COLOR,
    linecolor=AXIS_COLOR,
    tickfont=dict(color=FONT_COLOR, size=11),
    title_font=dict(color="#718096", size=12),
    showgrid=True,
    zeroline=False,
    showline=True,
)


def _theme(fig: go.Figure, title: str = "") -> go.Figure:
    """Apply unified light theme."""
    fig.update_layout(
        title=dict(
            text=f"<b>{title}</b>" if title else "",
            font=dict(size=15, color="#2D3748", family=FONT_FAMILY),
            x=0.0, xanchor="left",
        ),
        **_BASE_LAYOUT,
    )
    fig.update_xaxes(**_AXIS_STYLE)
    fig.update_yaxes(**_AXIS_STYLE)
    return fig


# ── 1. Bar Chart ───────────────────────────────────────────────────────────────
def make_bar_chart(
    df: pd.DataFrame,
    x_col: str,
    y_col: Optional[str] = None,
    top_n: int = 15,
    title: str = "",
    horizontal: bool = True,
) -> go.Figure:
    if y_col is None:
        plot_df = df[x_col].value_counts().head(top_n).reset_index()
        plot_df.columns = [x_col, "count"]
        y_col = "count"
    else:
        plot_df = (
            df.groupby(x_col)[y_col].sum()
            .reset_index()
            .sort_values(y_col, ascending=False)
            .head(top_n)
        )

    colors = [PALETTE[i % len(PALETTE)] for i in range(len(plot_df))]

    if horizontal:
        plot_df = plot_df.sort_values(y_col, ascending=True)
        fig = go.Figure(go.Bar(
            x=plot_df[y_col],
            y=plot_df[x_col].astype(str),
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            hovertemplate=f"<b>%{{y}}</b><br>{y_col}: %{{x:,.1f}}<extra></extra>",
        ))
    else:
        fig = go.Figure(go.Bar(
            x=plot_df[x_col].astype(str),
            y=plot_df[y_col],
            marker=dict(color=colors, line=dict(width=0)),
            hovertemplate=f"<b>%{{x}}</b><br>{y_col}: %{{y:,.1f}}<extra></extra>",
        ))

    return _theme(fig, title or f"Top {top_n} — {x_col}")


# ── 2. Line Chart ──────────────────────────────────────────────────────────────
def make_line_chart(
    df: pd.DataFrame,
    x_col: str,
    y_cols: List[str],
    title: str = "",
) -> go.Figure:
    fig = go.Figure()
    for i, y_col in enumerate(y_cols):
        plot_df = df[[x_col, y_col]].dropna().sort_values(x_col)
        c = PALETTE[i % len(PALETTE)]
        fig.add_trace(go.Scatter(
            x=plot_df[x_col], y=plot_df[y_col],
            mode="lines+markers", name=y_col,
            line=dict(color=c, width=2.5),
            marker=dict(size=5, color=c),
            fill="tozeroy" if i == 0 else None,
            fillcolor=f"rgba({int(c[1:3],16)},{int(c[3:5],16)},{int(c[5:],16)},0.08)" if i == 0 else None,
            hovertemplate=f"<b>{x_col}</b>: %{{x}}<br><b>{y_col}</b>: %{{y:,.2f}}<extra></extra>",
        ))
    return _theme(fig, title or f"{', '.join(y_cols)} over {x_col}")


# ── 3. Pie / Donut Chart ───────────────────────────────────────────────────────
def make_pie_chart(
    df: pd.DataFrame,
    col: str,
    top_n: int = 8,
    title: str = "",
) -> go.Figure:
    vc = df[col].value_counts().head(top_n)
    fig = go.Figure(go.Pie(
        labels=vc.index.astype(str).tolist(),
        values=vc.values.tolist(),
        hole=0.45,
        marker=dict(colors=PALETTE[:len(vc)], line=dict(color="#FFFFFF", width=2)),
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>%{percent}<extra></extra>",
    ))
    fig.update_layout(showlegend=True, legend=dict(orientation="v", x=1.02, y=0.5))
    return _theme(fig, title or f"{col} Distribution")


# ── 4. Scatter Plot ────────────────────────────────────────────────────────────
def make_scatter_plot(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: Optional[str] = None,
    title: str = "",
) -> go.Figure:
    cols = [x_col, y_col] + ([color_col] if color_col else [])
    plot_df = df[cols].dropna()

    if color_col and plot_df[color_col].nunique() <= 12:
        fig = go.Figure()
        for i, grp in enumerate(plot_df[color_col].unique()):
            sub = plot_df[plot_df[color_col] == grp]
            fig.add_trace(go.Scatter(
                x=sub[x_col], y=sub[y_col],
                mode="markers", name=str(grp),
                marker=dict(color=PALETTE[i % len(PALETTE)], size=8, opacity=0.8,
                            line=dict(color="#FFFFFF", width=1)),
                hovertemplate=f"<b>{color_col}</b>: {grp}<br>{x_col}: %{{x:,.2f}}<br>{y_col}: %{{y:,.2f}}<extra></extra>",
            ))
    else:
        fig = go.Figure(go.Scatter(
            x=plot_df[x_col], y=plot_df[y_col],
            mode="markers",
            marker=dict(
                color=plot_df[y_col], colorscale="Viridis",
                size=7, opacity=0.75,
                colorbar=dict(
                    title=dict(text=y_col, font=dict(color=FONT_COLOR)),
                    tickfont=dict(color=FONT_COLOR),
                ),
            ),
            hovertemplate=f"{x_col}: %{{x:,.2f}}<br>{y_col}: %{{y:,.2f}}<extra></extra>",
        ))

    return _theme(fig, title or f"{x_col} vs {y_col}")


# ── 5. Histogram ───────────────────────────────────────────────────────────────
def make_histogram(
    df: pd.DataFrame,
    col: str,
    bins: int = 25,
    title: str = "",
) -> go.Figure:
    data = df[col].dropna()
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=data, nbinsx=bins, name="Count",
        marker=dict(color=PALETTE[0], opacity=0.8, line=dict(color="#FFFFFF", width=0.8)),
        hovertemplate=f"{col}: %{{x}}<br>Count: %{{y}}<extra></extra>",
    ))
    try:
        from scipy.stats import gaussian_kde
        kde_x = np.linspace(data.min(), data.max(), 300)
        kde_y = gaussian_kde(data)(kde_x)
        h_counts, h_bins = np.histogram(data, bins=bins)
        scale = h_counts.max() / kde_y.max() if kde_y.max() > 0 else 1
        fig.add_trace(go.Scatter(
            x=kde_x, y=kde_y * scale,
            mode="lines", name="KDE",
            line=dict(color=PALETTE[1], width=2.5),
            hoverinfo="skip",
        ))
    except Exception:
        pass
    return _theme(fig, title or f"Distribution of {col}")


# ── 6. Heatmap (Correlation) ───────────────────────────────────────────────────
def make_heatmap(
    df: pd.DataFrame,
    corr_dict: Optional[dict] = None,
    title: str = "Correlation Matrix",
) -> go.Figure:
    if corr_dict:
        corr_df = pd.DataFrame(corr_dict)
    else:
        num_df = df.select_dtypes(include=[np.number])
        if num_df.shape[1] < 2:
            fig = go.Figure()
            fig.add_annotation(
                text="Need ≥ 2 numeric columns for correlation heatmap.",
                x=0.5, y=0.5, showarrow=False,
                font=dict(color=FONT_COLOR, size=14),
            )
            return _theme(fig, title)
        corr_df = num_df.corr()

    z = corr_df.values.copy()
    fig = go.Figure(go.Heatmap(
        z=z,
        x=corr_df.columns.tolist(),
        y=corr_df.columns.tolist(),
        colorscale=[
            [0.0, "#FF6B6B"],
            [0.5, "#F8F9FC"],
            [1.0, "#6C63FF"],
        ],
        zmid=0, zmin=-1, zmax=1,
        text=np.round(z, 2),
        texttemplate="%{text}",
        textfont=dict(size=10, color="#2D3748"),
        hovertemplate="<b>%{x}</b> × <b>%{y}</b><br>r = %{z:.3f}<extra></extra>",
        showscale=True,
        colorbar=dict(
            title=dict(text="r", font=dict(color=FONT_COLOR)),
            tickfont=dict(color=FONT_COLOR),
        ),
    ))
    return _theme(fig, title)


# ── Auto-Suggest Charts ────────────────────────────────────────────────────────
def auto_suggest_charts(df: pd.DataFrame, info) -> list:
    charts = []
    num_cols = info.numeric_cols
    cat_cols = info.categorical_cols
    dt_cols  = info.datetime_cols

    # 1. Categorical bar
    if cat_cols and num_cols:
        best_cat = min(cat_cols, key=lambda c: df[c].nunique())
        if df[best_cat].nunique() <= 30:
            fig = make_bar_chart(df, best_cat, num_cols[0], horizontal=True)
            charts.append((f"{best_cat} by {num_cols[0]}", fig))

    # 2. Pie of first categorical
    if cat_cols and df[cat_cols[0]].nunique() <= 12:
        fig = make_pie_chart(df, cat_cols[0])
        charts.append((f"{cat_cols[0]} Split", fig))

    # 3. Distribution of first numeric
    if num_cols:
        fig = make_histogram(df, num_cols[0])
        charts.append((f"Distribution of {num_cols[0]}", fig))

    # 4. Distribution of second numeric
    if len(num_cols) >= 2:
        fig = make_histogram(df, num_cols[1])
        charts.append((f"Distribution of {num_cols[1]}", fig))

    # 5. Correlation heatmap
    if len(num_cols) >= 2:
        fig = make_heatmap(df)
        charts.append(("Correlation Matrix", fig))

    # 6. Scatter of two numerics
    if len(num_cols) >= 2:
        clr = cat_cols[0] if cat_cols else None
        fig = make_scatter_plot(df, num_cols[0], num_cols[1], color_col=clr)
        charts.append((f"{num_cols[0]} vs {num_cols[1]}", fig))

    # 7. Line over time
    if dt_cols and num_cols:
        try:
            tmp = df[[dt_cols[0], num_cols[0]]].dropna().copy()
            tmp[dt_cols[0]] = pd.to_datetime(tmp[dt_cols[0]], errors="coerce")
            tmp = tmp.dropna().sort_values(dt_cols[0])
            if len(tmp) > 2:
                fig = make_line_chart(tmp, dt_cols[0], [num_cols[0]])
                charts.append((f"{num_cols[0]} over Time", fig))
        except Exception:
            pass

    return charts[:6]
