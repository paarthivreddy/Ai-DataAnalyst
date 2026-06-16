"""
agents/data_agent.py
====================
Smart Data Analysis Engine — NO API KEY REQUIRED.

Uses pattern matching + Pandas operations to answer natural language
questions about datasets. Works 100% offline, completely free.

Supported query types:
  - Summary / overview / describe
  - Mean / average / median
  - Max / min / highest / lowest
  - Count / unique / how many
  - Top N / bottom N
  - Missing values / nulls
  - Correlation
  - Filter / where
  - Group by / per / by
  - Total / sum
  - Distribution / spread
  - Outliers / anomalies
  - Trends / over time
  - Compare columns
  - Data types / schema
"""

import re
from typing import Any

import numpy as np
import pandas as pd


# ── Formatting Helpers ─────────────────────────────────────────────────────────
def _fmt_df(df: pd.DataFrame, max_rows: int = 20) -> str:
    if df.empty:
        return "No results found."
    n = min(len(df), max_rows)
    return f"**{len(df):,} rows**\n\n```\n{df.head(n).to_string(index=True)}\n```"


def _fmt_series(s: pd.Series, label: str = "", max_rows: int = 20) -> str:
    n = min(len(s), max_rows)
    header = f"**{label}**\n\n" if label else ""
    return f"{header}```\n{s.head(n).to_string()}\n```"


def _fmt_num(val: Any) -> str:
    try:
        if isinstance(val, float):
            return f"{val:,.4f}"
        return f"{val:,}"
    except Exception:
        return str(val)


# ── Column Finder ──────────────────────────────────────────────────────────────
def _find_col(query: str, df: pd.DataFrame) -> str | None:
    """Find the best matching column name mentioned in the query."""
    q_lower = query.lower()
    cols = df.columns.tolist()

    # Exact match
    for col in cols:
        if col.lower() in q_lower:
            return col

    # Partial match (longest first)
    matches = [c for c in cols if any(w in q_lower for w in c.lower().split("_"))]
    if matches:
        return max(matches, key=lambda c: len(c))

    return None


def _find_num_col(query: str, df: pd.DataFrame, info) -> str | None:
    """Find a numeric column mentioned in the query."""
    col = _find_col(query, df)
    if col and col in info.numeric_cols:
        return col
    # Fallback: first numeric column
    return info.numeric_cols[0] if info.numeric_cols else None


def _find_cat_col(query: str, df: pd.DataFrame, info) -> str | None:
    """Find a categorical column mentioned in the query."""
    col = _find_col(query, df)
    if col and col in info.categorical_cols:
        return col
    return info.categorical_cols[0] if info.categorical_cols else None


def _extract_n(query: str, default: int = 5) -> int:
    """Extract a number from the query (e.g. 'top 10', 'first 3')."""
    m = re.search(r"\b(\d+)\b", query)
    return int(m.group(1)) if m else default


# ── Query Handlers ─────────────────────────────────────────────────────────────

def _handle_summary(df: pd.DataFrame, info, profile: dict) -> dict:
    lines = [
        f"### 📊 Dataset Summary",
        f"- **Shape:** {df.shape[0]:,} rows × {df.shape[1]} columns",
        f"- **Numeric columns ({len(info.numeric_cols)}):** {', '.join(f'`{c}`' for c in info.numeric_cols[:8])}",
        f"- **Categorical columns ({len(info.categorical_cols)}):** {', '.join(f'`{c}`' for c in info.categorical_cols[:8])}",
        f"- **Missing values:** {sum(info.missing_values.values()):,} total cells",
        f"- **Duplicate rows:** {info.duplicate_rows:,}",
        f"- **Data quality score:** {profile.get('quality_score', 0)}/100",
        "",
        "**Numeric Statistics:**",
    ]
    num_stats = profile.get("numeric_stats", {})
    for col, s in list(num_stats.items())[:6]:
        lines.append(f"- `{col}`: mean={_fmt_num(s['mean'])}, min={_fmt_num(s['min'])}, max={_fmt_num(s['max'])}")
    return {"text": "\n".join(lines), "result_text": "", "code": None, "error": None, "success": True}


def _handle_missing(df: pd.DataFrame, info, profile: dict) -> dict:
    missing = profile.get("missing", {}).get("counts", {})
    pct = profile.get("missing", {}).get("pct", {})
    if not missing:
        text = "✅ **No missing values found!** Your dataset is complete."
    else:
        lines = [f"### ⚠️ Missing Values ({len(missing)} columns affected)\n"]
        for col, cnt in sorted(missing.items(), key=lambda x: -x[1]):
            lines.append(f"- `{col}`: **{cnt:,}** missing ({pct.get(col, 0):.1f}%)")
        total = sum(missing.values())
        total_cells = df.shape[0] * df.shape[1]
        lines.append(f"\n**Total:** {total:,} missing cells out of {total_cells:,} ({total/total_cells*100:.2f}%)")
        text = "\n".join(lines)
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_mean(query: str, df: pd.DataFrame, info) -> dict:
    col = _find_num_col(query, df, info)
    if not col:
        return {"text": "❌ No numeric column found for average calculation.", "result_text": "", "code": None, "error": None, "success": False}
    val = df[col].mean()
    median = df[col].median()
    text = (
        f"### 📊 Statistics for `{col}`\n"
        f"- **Mean (Average):** {_fmt_num(val)}\n"
        f"- **Median:** {_fmt_num(median)}\n"
        f"- **Std Dev:** {_fmt_num(df[col].std())}\n"
        f"- **Min:** {_fmt_num(df[col].min())} | **Max:** {_fmt_num(df[col].max())}"
    )
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_max(query: str, df: pd.DataFrame, info) -> dict:
    col = _find_num_col(query, df, info)
    if not col:
        return {"text": "❌ No numeric column found.", "result_text": "", "code": None, "error": None, "success": False}
    val = df[col].max()
    row = df[df[col] == val].head(3)
    text = f"### 🔝 Maximum of `{col}`\n**{_fmt_num(val)}**\n\nRow(s) with maximum value:"
    return {"text": text, "result_text": _fmt_df(row), "code": None, "error": None, "success": True}


def _handle_min(query: str, df: pd.DataFrame, info) -> dict:
    col = _find_num_col(query, df, info)
    if not col:
        return {"text": "❌ No numeric column found.", "result_text": "", "code": None, "error": None, "success": False}
    val = df[col].min()
    row = df[df[col] == val].head(3)
    text = f"### 🔻 Minimum of `{col}`\n**{_fmt_num(val)}**\n\nRow(s) with minimum value:"
    return {"text": text, "result_text": _fmt_df(row), "code": None, "error": None, "success": True}


def _handle_top_n(query: str, df: pd.DataFrame, info) -> dict:
    n = _extract_n(query, 5)
    col = _find_num_col(query, df, info)
    q_lower = query.lower()
    if "bottom" in q_lower or "lowest" in q_lower or "worst" in q_lower or "least" in q_lower:
        ascending = True
        label = f"Bottom {n}"
    else:
        ascending = False
        label = f"Top {n}"
    if not col:
        # Fall back to value counts of best categorical
        cat_col = _find_cat_col(query, df, info)
        if cat_col:
            result = df[cat_col].value_counts().head(n)
            text = f"### 📊 {label} values in `{cat_col}`"
            return {"text": text, "result_text": _fmt_series(result), "code": None, "error": None, "success": True}
        return {"text": "❌ No suitable column found.", "result_text": "", "code": None, "error": None, "success": False}
    result = df.nsmallest(n, col) if ascending else df.nlargest(n, col)
    text = f"### 📊 {label} rows by `{col}`"
    return {"text": text, "result_text": _fmt_df(result), "code": None, "error": None, "success": True}


def _handle_unique(query: str, df: pd.DataFrame, info) -> dict:
    col = _find_col(query, df)
    if col:
        unique_count = df[col].nunique()
        sample = df[col].dropna().unique()[:10]
        text = (
            f"### 🏷️ Unique values in `{col}`\n"
            f"**{unique_count:,} unique values**\n\n"
            f"Sample: {', '.join(str(v) for v in sample)}"
        )
    else:
        lines = ["### 🏷️ Unique Value Counts per Column\n"]
        for c in df.columns:
            lines.append(f"- `{c}`: **{df[c].nunique():,}** unique values")
        text = "\n".join(lines)
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_count(query: str, df: pd.DataFrame, info) -> dict:
    col = _find_cat_col(query, df, info) or _find_col(query, df)
    if col and col in info.categorical_cols:
        vc = df[col].value_counts()
        text = f"### 📊 Value counts for `{col}` ({df[col].nunique()} unique)"
        return {"text": text, "result_text": _fmt_series(vc, max_rows=15), "code": None, "error": None, "success": True}
    text = f"### 📊 Dataset has **{df.shape[0]:,} rows** and **{df.shape[1]} columns**."
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_correlation(query: str, df: pd.DataFrame, info, profile: dict) -> dict:
    corr_dict = profile.get("correlation", {})
    if not corr_dict:
        return {"text": "❌ Need at least 2 numeric columns for correlation.", "result_text": "", "code": None, "error": None, "success": False}
    corr_df = pd.DataFrame(corr_dict).round(3)

    # Find strongest correlations (off-diagonal)
    pairs = []
    cols = corr_df.columns.tolist()
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            val = corr_df.iloc[i, j]
            pairs.append((cols[i], cols[j], val))
    pairs.sort(key=lambda x: abs(x[2]), reverse=True)

    lines = ["### 🔗 Correlation Analysis\n"]
    lines.append("**Top correlations:**")
    for c1, c2, v in pairs[:8]:
        strength = "Strong" if abs(v) > 0.7 else "Moderate" if abs(v) > 0.4 else "Weak"
        direction = "positive ↑" if v > 0 else "negative ↓"
        lines.append(f"- `{c1}` ↔ `{c2}`: **{v:.3f}** ({strength} {direction})")

    return {"text": "\n".join(lines), "result_text": _fmt_df(corr_df), "code": None, "error": None, "success": True}


def _handle_outliers(query: str, df: pd.DataFrame, info, profile: dict) -> dict:
    outliers = profile.get("outliers", {})
    if not outliers:
        return {"text": "✅ **No significant outliers detected** in any numeric column (IQR method).", "result_text": "", "code": None, "error": None, "success": True}
    lines = ["### ⚠️ Outliers Detected (IQR Method)\n"]
    for col, info_o in outliers.items():
        lines.append(
            f"- `{col}`: **{info_o['count']} outliers** ({info_o['pct']:.1f}%) "
            f"outside [{_fmt_num(info_o['lower_bound'])}, {_fmt_num(info_o['upper_bound'])}]"
        )
    return {"text": "\n".join(lines), "result_text": "", "code": None, "error": None, "success": True}


def _handle_sum(query: str, df: pd.DataFrame, info) -> dict:
    col = _find_num_col(query, df, info)
    if not col:
        # Show all column sums
        sums = df[info.numeric_cols].sum()
        text = "### ∑ Column Totals"
        return {"text": text, "result_text": _fmt_series(sums), "code": None, "error": None, "success": True}
    val = df[col].sum()
    text = f"### ∑ Total / Sum of `{col}`\n**{_fmt_num(val)}**"
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_groupby(query: str, df: pd.DataFrame, info) -> dict:
    cat_col = _find_cat_col(query, df, info)
    num_col = _find_num_col(query, df, info)
    if not cat_col or not num_col:
        return {"text": "❌ Could not identify group-by and metric columns.", "result_text": "", "code": None, "error": None, "success": False}

    q_lower = query.lower()
    if any(w in q_lower for w in ["average", "mean"]):
        result = df.groupby(cat_col)[num_col].mean().sort_values(ascending=False).round(2)
        agg_label = "Average"
    elif any(w in q_lower for w in ["total", "sum"]):
        result = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False).round(2)
        agg_label = "Total"
    elif any(w in q_lower for w in ["max", "highest", "maximum"]):
        result = df.groupby(cat_col)[num_col].max().sort_values(ascending=False).round(2)
        agg_label = "Max"
    elif any(w in q_lower for w in ["min", "lowest", "minimum"]):
        result = df.groupby(cat_col)[num_col].min().sort_values(ascending=False).round(2)
        agg_label = "Min"
    else:
        result = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False).round(2)
        agg_label = "Sum"

    text = f"### 📊 {agg_label} of `{num_col}` grouped by `{cat_col}`"
    return {"text": text, "result_text": _fmt_series(result, max_rows=20), "code": None, "error": None, "success": True}


def _handle_filter(query: str, df: pd.DataFrame, info) -> dict:
    col = _find_num_col(query, df, info) or _find_cat_col(query, df, info)
    if not col:
        return {"text": "❌ Could not identify which column to filter on.", "result_text": "", "code": None, "error": None, "success": False}

    q_lower = query.lower()
    # Try to extract operator and value
    # Patterns: > 100, < 50, >= 200, == "value", contains "text"
    m = re.search(r"(>=|<=|>|<|==|=)\s*([0-9.]+)", query)
    if m and col in info.numeric_cols:
        op, val_str = m.group(1), float(m.group(2))
        ops = {">=": pd.Series.ge, "<=": pd.Series.le, ">": pd.Series.gt, "<": pd.Series.lt, "==": pd.Series.eq, "=": pd.Series.eq}
        op_fn = ops.get(op, pd.Series.gt)
        filtered = df[op_fn(df[col], val_str)]
        text = f"### 🔍 Rows where `{col}` {op} {val_str}\n**{len(filtered):,} rows matched**"
        return {"text": text, "result_text": _fmt_df(filtered.head(20)), "code": None, "error": None, "success": True}

    # String filter
    m_str = re.search(r"""["'](.+?)["']""", query)
    if m_str:
        val_str = m_str.group(1)
        filtered = df[df[col].astype(str).str.contains(val_str, case=False, na=False)]
        text = f"### 🔍 Rows where `{col}` contains '{val_str}'\n**{len(filtered):,} rows matched**"
        return {"text": text, "result_text": _fmt_df(filtered.head(20)), "code": None, "error": None, "success": True}

    # Above/below average
    if "above average" in q_lower or "greater than average" in q_lower:
        avg = df[col].mean()
        filtered = df[df[col] > avg]
        text = f"### 🔍 Rows where `{col}` > average ({_fmt_num(avg)})\n**{len(filtered):,} rows**"
        return {"text": text, "result_text": _fmt_df(filtered.head(20)), "code": None, "error": None, "success": True}

    return {"text": f"❌ Could not parse filter condition. Try: 'filter where {col} > 100'", "result_text": "", "code": None, "error": None, "success": False}


def _handle_dtype(df: pd.DataFrame, info) -> dict:
    lines = ["### 🏷️ Column Data Types\n"]
    for col, dtype in df.dtypes.items():
        tag = "🔢" if col in info.numeric_cols else "📅" if col in info.datetime_cols else "🔤"
        lines.append(f"- {tag} `{col}` → **{dtype}**")
    return {"text": "\n".join(lines), "result_text": "", "code": None, "error": None, "success": True}


def _handle_distribution(query: str, df: pd.DataFrame, info, profile: dict) -> dict:
    col = _find_num_col(query, df, info)
    if not col:
        return {"text": "❌ Please specify a numeric column for distribution analysis.", "result_text": "", "code": None, "error": None, "success": False}
    s = profile.get("numeric_stats", {}).get(col, {})
    skew = s.get("skewness", 0)
    skew_label = "right-skewed (positively skewed)" if skew > 0.5 else "left-skewed (negatively skewed)" if skew < -0.5 else "approximately symmetric"
    text = (
        f"### 📊 Distribution of `{col}`\n\n"
        f"| Stat | Value |\n|---|---|\n"
        f"| Mean | {_fmt_num(s.get('mean', 0))} |\n"
        f"| Median | {_fmt_num(s.get('median', 0))} |\n"
        f"| Std Dev | {_fmt_num(s.get('std', 0))} |\n"
        f"| Min | {_fmt_num(s.get('min', 0))} |\n"
        f"| 25th %ile | {_fmt_num(s.get('25%', 0))} |\n"
        f"| 75th %ile | {_fmt_num(s.get('75%', 0))} |\n"
        f"| Max | {_fmt_num(s.get('max', 0))} |\n"
        f"| Skewness | {skew:.3f} ({skew_label}) |\n"
        f"| Kurtosis | {s.get('kurtosis', 0):.3f} |"
    )
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_trend(query: str, df: pd.DataFrame, info) -> dict:
    # Try datetime column + numeric column
    dt_col = info.datetime_cols[0] if info.datetime_cols else None
    num_col = _find_num_col(query, df, info)
    if not num_col:
        return {"text": "❌ No numeric column found for trend analysis.", "result_text": "", "code": None, "error": None, "success": False}
    if dt_col:
        tmp = df[[dt_col, num_col]].dropna().copy()
        tmp[dt_col] = pd.to_datetime(tmp[dt_col], errors="coerce")
        tmp = tmp.dropna().sort_values(dt_col)
        if len(tmp) < 2:
            return {"text": "❌ Not enough datetime data for trend analysis.", "result_text": "", "code": None, "error": None, "success": False}
        first_val = tmp[num_col].iloc[0]
        last_val = tmp[num_col].iloc[-1]
        change = ((last_val - first_val) / first_val * 100) if first_val != 0 else 0
        direction = "📈 increasing" if change > 0 else "📉 decreasing" if change < 0 else "➡️ flat"
        text = (
            f"### 📈 Trend Analysis: `{num_col}` over `{dt_col}`\n\n"
            f"- **First value:** {_fmt_num(first_val)}\n"
            f"- **Last value:** {_fmt_num(last_val)}\n"
            f"- **Overall change:** {change:+.1f}% ({direction})\n"
            f"- **Period:** {tmp[dt_col].min().date()} → {tmp[dt_col].max().date()}"
        )
        return {"text": text, "result_text": "", "code": None, "error": None, "success": True}
    else:
        # No datetime — use index trend
        series = df[num_col].dropna().reset_index(drop=True)
        first_half = series[:len(series)//2].mean()
        second_half = series[len(series)//2:].mean()
        direction = "📈 increasing" if second_half > first_half else "📉 decreasing"
        text = (
            f"### 📈 Trend Analysis: `{num_col}` (by row index)\n\n"
            f"- **First half avg:** {_fmt_num(first_half)}\n"
            f"- **Second half avg:** {_fmt_num(second_half)}\n"
            f"- **Trend:** {direction}"
        )
        return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_help(df: pd.DataFrame, info) -> dict:
    col_list = ", ".join(f"`{c}`" for c in df.columns[:10])
    text = f"""### 💡 What can I help you with?

**Dataset columns:** {col_list}{'...' if len(df.columns) > 10 else ''}

**Try asking:**
- *"Give me a summary of this dataset"*
- *"What is the average {info.numeric_cols[0] if info.numeric_cols else 'sales'}?"*
- *"Show top 10 by {info.numeric_cols[0] if info.numeric_cols else 'revenue'}"*
- *"Which column has the most missing values?"*
- *"Show value counts for {info.categorical_cols[0] if info.categorical_cols else 'category'}"*
- *"What is the correlation between numeric columns?"*
- *"Are there any outliers?"*
- *"Show rows where {info.numeric_cols[0] if info.numeric_cols else 'sales'} > 500"*
- *"Group by {info.categorical_cols[0] if info.categorical_cols else 'region'} and show average {info.numeric_cols[0] if info.numeric_cols else 'sales'}"*
- *"What are the data types?"*
- *"Show the distribution of {info.numeric_cols[0] if info.numeric_cols else 'profit'}"*
"""
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_duplicates(df: pd.DataFrame, info) -> dict:
    n_dup = df.duplicated().sum()
    if n_dup == 0:
        text = "✅ **No duplicate rows found** in the dataset."
    else:
        dups = df[df.duplicated(keep=False)].head(10)
        text = f"### 🔁 Duplicate Rows\n**{n_dup:,} duplicate rows** found ({n_dup/len(df)*100:.1f}% of data)"
        return {"text": text, "result_text": _fmt_df(dups), "code": None, "error": None, "success": True}
    return {"text": text, "result_text": "", "code": None, "error": None, "success": True}


def _handle_compare(query: str, df: pd.DataFrame, info, profile: dict) -> dict:
    """Compare statistics across all numeric columns."""
    if not info.numeric_cols:
        return {"text": "❌ No numeric columns to compare.", "result_text": "", "code": None, "error": None, "success": False}
    stats = df[info.numeric_cols].describe().round(3)
    text = "### 📊 Comparison Across All Numeric Columns"
    return {"text": text, "result_text": _fmt_df(stats), "code": None, "error": None, "success": True}


# ── Intent Router ──────────────────────────────────────────────────────────────
def _route(query: str) -> str:
    q = query.lower()

    if any(w in q for w in ["summary", "overview", "about", "describe", "tell me about", "what is this"]):
        return "summary"
    if any(w in q for w in ["missing", "null", "nan", "empty", "incomplete"]):
        return "missing"
    if any(w in q for w in ["duplicate", "repeated", "copy"]):
        return "duplicates"
    if any(w in q for w in ["outlier", "anomal", "unusual", "extreme", "weird"]):
        return "outliers"
    if any(w in q for w in ["correlation", "correlate", "relationship", "related", "associated"]):
        return "correlation"
    if any(w in q for w in ["type", "dtype", "schema", "column type", "data type"]):
        return "dtype"
    if any(w in q for w in ["distribution", "spread", "quartile", "percentile", "skew"]):
        return "distribution"
    if any(w in q for w in ["trend", "over time", "change", "growth", "progress"]):
        return "trend"
    if any(w in q for w in ["filter", "where", "condition", "only", "rows with", "show me rows", "greater than", "less than", "above", "below"]):
        return "filter"
    if any(w in q for w in ["group by", "per ", " by ", "each ", "grouped", "breakdown"]):
        return "groupby"
    if any(w in q for w in ["top ", "best ", "highest", "largest", "bottom ", "worst", "lowest", "smallest"]):
        return "top_n"
    if any(w in q for w in ["total", "sum", "summ"]):
        return "sum"
    if any(w in q for w in ["average", "mean", "avg"]):
        return "mean"
    if any(w in q for w in ["median"]):
        return "median"
    if any(w in q for w in ["maximum", " max ", "highest value"]):
        return "max"
    if any(w in q for w in ["minimum", " min ", "lowest value"]):
        return "min"
    if any(w in q for w in ["unique", "distinct", "different"]):
        return "unique"
    if any(w in q for w in ["count", "how many", "number of"]):
        return "count"
    if any(w in q for w in ["compare", "versus", " vs ", "difference"]):
        return "compare"
    if any(w in q for w in ["help", "what can", "example", "prompt", "suggest"]):
        return "help"
    return "unknown"


# ── SmartAnalysisEngine ────────────────────────────────────────────────────────
class SmartAnalysisEngine:
    """
    Rule-based Natural Language → Pandas analysis engine.
    No API key required. Works 100% offline.
    """

    def __init__(self, df: pd.DataFrame, profile: dict, info):
        self.df = df
        self.profile = profile
        self.info = info
        self._history: list[dict] = []

    def analyze(self, question: str) -> dict[str, Any]:
        intent = _route(question)
        df, info, profile = self.df, self.info, self.profile

        handlers = {
            "summary":      lambda: _handle_summary(df, info, profile),
            "missing":      lambda: _handle_missing(df, info, profile),
            "duplicates":   lambda: _handle_duplicates(df, info),
            "outliers":     lambda: _handle_outliers(question, df, info, profile),
            "correlation":  lambda: _handle_correlation(question, df, info, profile),
            "dtype":        lambda: _handle_dtype(df, info),
            "distribution": lambda: _handle_distribution(question, df, info, profile),
            "trend":        lambda: _handle_trend(question, df, info),
            "filter":       lambda: _handle_filter(question, df, info),
            "groupby":      lambda: _handle_groupby(question, df, info),
            "top_n":        lambda: _handle_top_n(question, df, info),
            "sum":          lambda: _handle_sum(question, df, info),
            "mean":         lambda: _handle_mean(question, df, info),
            "median":       lambda: _handle_mean(question, df, info),
            "max":          lambda: _handle_max(question, df, info),
            "min":          lambda: _handle_min(question, df, info),
            "unique":       lambda: _handle_unique(question, df, info),
            "count":        lambda: _handle_count(question, df, info),
            "compare":      lambda: _handle_compare(question, df, info, profile),
            "help":         lambda: _handle_help(df, info),
        }

        if intent in handlers:
            result = handlers[intent]()
        else:
            # Unknown — give smart fallback
            col = _find_col(question, df)
            if col and col in info.numeric_cols:
                result = _handle_distribution(question, df, info, profile)
            elif col and col in info.categorical_cols:
                result = _handle_count(question, df, info)
            else:
                result = {
                    "text": (
                        f"🤔 I couldn't fully understand that question. "
                        f"Here's what I know:\n\n"
                        + _handle_summary(df, info, profile)["text"]
                        + "\n\n💡 Type **'help'** to see example questions."
                    ),
                    "result_text": "", "code": None, "error": None, "success": True,
                }

        # Log history
        self._history.append({"role": "user", "content": question})
        self._history.append({"role": "assistant", "content": result.get("text", "")[:300]})
        if len(self._history) > 20:
            self._history = self._history[-20:]

        return result

    def clear_memory(self):
        self._history = []

    def update_dataframe(self, df: pd.DataFrame, profile: dict, info):
        self.df = df
        self.profile = profile
        self.info = info
        self.clear_memory()


# Alias so app.py import stays the same
DataAnalystAgent = SmartAnalysisEngine
