"""
utils/insights.py
=================
Pure-Python Statistical Insights Generator — NO API KEY REQUIRED.

Generates comprehensive business insights entirely from Pandas statistics.
Works 100% offline, instantly, for any dataset.
"""

import numpy as np
import pandas as pd


def generate_insights(df: pd.DataFrame, profile: dict, *args, **kwargs) -> str:
    """
    Generate structured Markdown business insights from dataset statistics.
    No API key required — uses pure Pandas analysis.
    """
    lines = []

    # ── Key Findings ──────────────────────────────────────────────────────────
    lines.append("## 🔍 Key Findings\n")
    num_stats = profile.get("numeric_stats", {})
    cat_stats = profile.get("categorical_stats", {})
    missing_info = profile.get("missing", {})
    quality = profile.get("quality_score", 0)

    lines.append(f"- The dataset contains **{df.shape[0]:,} rows** and **{df.shape[1]} columns** with a data quality score of **{quality}/100**.")

    total_missing = missing_info.get("total_missing", 0)
    if total_missing > 0:
        worst_col = max(missing_info.get("counts", {}).items(), key=lambda x: x[1], default=(None, 0))
        lines.append(f"- **{total_missing:,} missing values** found across {missing_info.get('incomplete_cols', 0)} columns; `{worst_col[0]}` is most affected ({worst_col[1]:,} missing).")
    else:
        lines.append("- ✅ The dataset is **complete** with no missing values.")

    if num_stats:
        best_col = max(num_stats.items(), key=lambda x: x[1].get("mean", 0))
        lines.append(f"- The highest average numeric metric is **`{best_col[0]}`** with mean = **{best_col[1]['mean']:,.2f}**.")

    if cat_stats:
        top_cat_col = min(cat_stats.items(), key=lambda x: x[1].get("unique_count", 999))
        top_val = top_cat_col[1].get("top_value", "N/A")
        top_pct = top_cat_col[1].get("top_value_pct", 0)
        lines.append(f"- In **`{top_cat_col[0]}`**, the dominant category is **'{top_val}'** representing **{top_pct:.1f}%** of records.")

    dup_rows = profile.get("shape", {})
    dup = df.duplicated().sum()
    if dup > 0:
        lines.append(f"- ⚠️ **{dup:,} duplicate rows** detected ({dup/len(df)*100:.1f}% of data) — consider deduplication.")

    if num_stats:
        high_var = [(c, s["std"]/s["mean"]) for c, s in num_stats.items() if s.get("mean", 0) != 0]
        if high_var:
            most_var = max(high_var, key=lambda x: x[1])
            lines.append(f"- **`{most_var[0]}`** shows the highest variability (CV = {most_var[1]:.2f}), indicating inconsistent values.")

    # ── Trends ────────────────────────────────────────────────────────────────
    lines.append("\n## 📈 Trends\n")
    dt_cols = [c for c in df.columns if c in (profile.get("datetime_cols", []) or [])]

    if dt_cols and num_stats:
        dt_col = dt_cols[0]
        num_col = list(num_stats.keys())[0]
        try:
            tmp = df[[dt_col, num_col]].dropna().copy()
            tmp[dt_col] = pd.to_datetime(tmp[dt_col], errors="coerce")
            tmp = tmp.dropna().sort_values(dt_col)
            if len(tmp) >= 4:
                half = len(tmp) // 2
                first_avg = tmp[num_col].iloc[:half].mean()
                second_avg = tmp[num_col].iloc[half:].mean()
                pct_change = (second_avg - first_avg) / first_avg * 100 if first_avg else 0
                direction = "increasing 📈" if pct_change > 0 else "decreasing 📉"
                lines.append(f"- **`{num_col}`** is {direction} over time, with a **{abs(pct_change):.1f}%** change from first to second half of the dataset.")
        except Exception:
            pass

    for col, s in list(num_stats.items())[:3]:
        if s["mean"] > 0:
            skew = s.get("skewness", 0)
            if abs(skew) > 1:
                direction = "right-skewed (long upper tail)" if skew > 0 else "left-skewed (long lower tail)"
                lines.append(f"- **`{col}`** is {direction} with skewness = {skew:.2f}, meaning outliers pull the mean {'above' if skew > 0 else 'below'} the median.")

    for col, s in list(cat_stats.items())[:2]:
        top_vals = list(s.get("top_values", {}).items())[:3]
        if top_vals:
            top_str = ", ".join(f"'{k}' ({v:,})" for k, v in top_vals)
            lines.append(f"- Top values in **`{col}`**: {top_str}.")

    if not lines[-1].startswith("- "):
        lines.append("- No datetime column detected; row-index-based trend analysis applied.")

    # ── Anomalies ─────────────────────────────────────────────────────────────
    lines.append("\n## ⚠️ Anomalies & Outliers\n")
    outliers = profile.get("outliers", {})
    if outliers:
        for col, info_o in list(outliers.items())[:5]:
            lines.append(
                f"- **`{col}`** has **{info_o['count']} outliers** ({info_o['pct']:.1f}%) "
                f"outside [{info_o['lower_bound']:,.2f}, {info_o['upper_bound']:,.2f}] — review for data entry errors."
            )
    else:
        lines.append("- ✅ No significant outliers detected using the IQR method across numeric columns.")

    if total_missing > 0:
        high_missing = {k: v for k, v in missing_info.get("pct", {}).items() if v > 20}
        for col, pct in list(high_missing.items())[:3]:
            lines.append(f"- **`{col}`** has **{pct:.1f}% missing data** — imputation or removal recommended.")

    for col, s in list(num_stats.items())[:3]:
        zeros = s.get("zeros", 0)
        if zeros > 0 and zeros / s.get("count", 1) > 0.1:
            lines.append(f"- **`{col}`** contains **{zeros:,} zero values** ({zeros/s.get('count',1)*100:.1f}%) — verify if zeros are valid or missing.")

    # ── Correlations ──────────────────────────────────────────────────────────
    lines.append("\n## 🔗 Correlations\n")
    corr_dict = profile.get("correlation", {})
    if corr_dict and len(corr_dict) >= 2:
        corr_df = pd.DataFrame(corr_dict)
        pairs = []
        cols_c = corr_df.columns.tolist()
        for i in range(len(cols_c)):
            for j in range(i + 1, len(cols_c)):
                val = float(corr_df.iloc[i, j])
                pairs.append((cols_c[i], cols_c[j], val))
        pairs.sort(key=lambda x: abs(x[2]), reverse=True)
        for c1, c2, v in pairs[:5]:
            strength = "strong" if abs(v) > 0.7 else "moderate" if abs(v) > 0.4 else "weak"
            direction = "positive" if v > 0 else "negative"
            lines.append(f"- **`{c1}`** and **`{c2}`** have a **{strength} {direction} correlation** (r = {v:.3f}).")
    else:
        lines.append("- Not enough numeric columns (need ≥ 2) to compute meaningful correlations.")

    # ── Revenue / Growth Opportunities ────────────────────────────────────────
    lines.append("\n## 💰 Revenue & Growth Opportunities\n")
    revenue_keywords = ["sales", "revenue", "profit", "amount", "price", "value", "income", "earn"]

    rev_cols = [c for c in num_stats if any(k in c.lower() for k in revenue_keywords)]
    if rev_cols:
        rc = rev_cols[0]
        s = num_stats[rc]
        lines.append(f"- Focus on **`{rc}`** (total = {df[rc].sum():,.0f}) — optimizing top performers can significantly boost overall results.")
        top_cat = None
        for cc in cat_stats:
            try:
                top_group = df.groupby(cc)[rc].sum().idxmax()
                top_val_sum = df.groupby(cc)[rc].sum().max()
                lines.append(f"- The **'{top_group}'** segment in `{cc}` generates the highest **`{rc}`** total ({top_val_sum:,.0f}) — prioritize investment here.")
                break
            except Exception:
                pass
        lines.append(f"- Records with **`{rc}`** below average ({s['mean']:,.2f}) represent {(df[rc] < s['mean']).sum():,} rows — target these for improvement.")
    else:
        if num_stats:
            lines.append(f"- Focus resources on maximizing the top-performing **`{list(num_stats.keys())[0]}`** segments.")
        for col, s in list(cat_stats.items())[:2]:
            top_vals = list(s.get("top_values", {}).keys())[:2]
            if top_vals:
                lines.append(f"- Leverage the dominant **`{col}`** categories: **{', '.join(str(v) for v in top_vals)}** for targeted growth.")
    lines.append("- Reducing **missing data** and **duplicate records** will improve data-driven decision accuracy.")

    # ── Risk Indicators ───────────────────────────────────────────────────────
    lines.append("\n## 🚨 Risk Indicators\n")
    if total_missing / max(df.shape[0] * df.shape[1], 1) > 0.05:
        lines.append(f"- **High missing data rate** ({missing_info.get('total_missing_pct', 0):.1f}%) may skew analysis results — address before making decisions.")
    if dup > 0:
        lines.append(f"- **{dup:,} duplicate records** could inflate metrics and lead to double-counting in reports.")
    if outliers:
        lines.append(f"- **Outliers in {len(outliers)} columns** may distort averages and model predictions.")
    for col, s in list(num_stats.items())[:3]:
        if s.get("negatives", 0) > 0 and any(k in col.lower() for k in ["sales", "revenue", "profit", "price"]):
            lines.append(f"- ⚠️ **`{col}`** contains **{s['negatives']} negative values** — verify if these are returns, refunds, or errors.")
    if quality < 70:
        lines.append(f"- **Low data quality score ({quality}/100)** — data may not be reliable for high-stakes decisions without cleaning.")
    if len(lines) == 0 or not lines[-1].startswith("- "):
        lines.append("- Overall data quality appears acceptable. Monitor for new anomalies as data grows.")

    # ── Recommendations ───────────────────────────────────────────────────────
    lines.append("\n## ✅ Actionable Recommendations\n")
    recs = []

    if total_missing > 0:
        recs.append("**Address missing data** — impute using median (numeric) or mode (categorical), or remove rows with >50% missing values.")
    if dup > 0:
        recs.append(f"**Deduplicate the dataset** — remove or investigate {dup:,} duplicate rows to ensure data integrity.")
    if outliers:
        top_outlier = list(outliers.keys())[0]
        recs.append(f"**Investigate outliers in `{top_outlier}`** — cap extreme values using IQR clipping or verify data sources.")

    if rev_cols:
        recs.append(f"**Segment analysis on `{rev_cols[0]}`** — break down by categories to identify high-value vs. low-value segments.")

    if corr_dict and pairs:
        top_pair = pairs[0]
        if abs(top_pair[2]) > 0.6:
            recs.append(f"**Leverage correlation between `{top_pair[0]}` and `{top_pair[1]}`** (r={top_pair[2]:.2f}) for predictive modeling.")

    for col, s in list(cat_stats.items())[:1]:
        if s.get("cardinality_ratio", 0) > 0.8:
            recs.append(f"**Reduce cardinality in `{col}`** — too many unique values ({s['unique_count']}) may hinder grouping analysis.")

    recs.append("**Automate data validation** — set up alerts for missing values, duplicates, and outliers in production pipelines.")
    recs.append("**Build KPI dashboards** tracking key metrics over time for continuous monitoring.")
    recs.append("**Document data lineage** — record the source, collection date, and transformation steps for each column.")

    for i, r in enumerate(recs[:7], 1):
        lines.append(f"{i}. {r}")

    return "\n".join(lines)


def generate_summary(df: pd.DataFrame, profile: dict, *args, **kwargs) -> str:
    """Generate a concise executive summary from statistics. No API key needed."""
    shape = df.shape
    quality = profile.get("quality_score", 0)
    num_stats = profile.get("numeric_stats", {})
    cat_stats = profile.get("categorical_stats", {})
    missing = profile.get("missing", {}).get("total_missing", 0)

    key_metric = ""
    if num_stats:
        best = list(num_stats.items())[0]
        key_metric = f" Key metric **`{best[0]}`** has a mean of **{best[1]['mean']:,.2f}**."

    top_segment = ""
    if cat_stats:
        top_c = list(cat_stats.items())[0]
        top_segment = f" The most common **`{top_c[0]}`** is **'{top_c[1].get('top_value', '')}'** ({top_c[1].get('top_value_pct', 0):.1f}% of records)."

    missing_note = f" There are **{missing:,} missing values** requiring attention." if missing > 0 else " The dataset is **complete with no missing values**."

    return (
        f"This dataset contains **{shape[0]:,} rows × {shape[1]} columns** with a data quality score of **{quality}/100**."
        f"{missing_note}"
        f"{key_metric}"
        f"{top_segment}"
        f" Analysis covers {len(num_stats)} numeric and {len(cat_stats)} categorical features."
    )
