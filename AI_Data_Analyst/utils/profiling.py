"""
utils/profiling.py
==================
Dataset profiling, EDA statistics, correlation matrix,
outlier detection, and data quality scoring.
"""

from typing import Any
import numpy as np
import pandas as pd
from scipy import stats


# ── Main Profile Function ──────────────────────────────────────────────────────
def generate_profile(df: pd.DataFrame) -> dict[str, Any]:
    """
    Generate a comprehensive profile of the dataset.

    Returns a dict with keys:
        shape, dtypes, missing, numeric_stats, categorical_stats,
        correlation, outliers, quality_score, quality_breakdown
    """
    profile = {
        "shape": {"rows": len(df), "cols": len(df.columns)},
        "dtypes": df.dtypes.astype(str).to_dict(),
        "missing": _missing_values(df),
        "numeric_stats": _numeric_stats(df),
        "categorical_stats": _categorical_stats(df),
        "correlation": _correlation_matrix(df),
        "outliers": _detect_outliers(df),
    }
    profile["quality_score"], profile["quality_breakdown"] = _quality_score(df, profile)
    return profile


# ── Missing Values ─────────────────────────────────────────────────────────────
def _missing_values(df: pd.DataFrame) -> dict:
    """Per-column missing value counts and percentages."""
    total = len(df)
    counts = df.isnull().sum()
    pct = (counts / total * 100).round(2)
    return {
        "counts": counts[counts > 0].to_dict(),
        "pct": pct[pct > 0].to_dict(),
        "total_missing": int(counts.sum()),
        "total_missing_pct": round(counts.sum() / (total * len(df.columns)) * 100, 2),
        "complete_cols": int((counts == 0).sum()),
        "incomplete_cols": int((counts > 0).sum()),
    }


# ── Numeric Stats ──────────────────────────────────────────────────────────────
def _numeric_stats(df: pd.DataFrame) -> dict:
    """Descriptive statistics for all numeric columns."""
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty:
        return {}

    desc = num_df.describe().T
    result = {}
    for col in num_df.columns:
        col_data = num_df[col].dropna()
        result[col] = {
            "count": int(desc.loc[col, "count"]),
            "mean": round(float(desc.loc[col, "mean"]), 4),
            "std": round(float(desc.loc[col, "std"]), 4),
            "min": round(float(desc.loc[col, "min"]), 4),
            "25%": round(float(desc.loc[col, "25%"]), 4),
            "median": round(float(desc.loc[col, "50%"]), 4),
            "75%": round(float(desc.loc[col, "75%"]), 4),
            "max": round(float(desc.loc[col, "max"]), 4),
            "skewness": round(float(col_data.skew()), 4) if len(col_data) > 2 else 0,
            "kurtosis": round(float(col_data.kurt()), 4) if len(col_data) > 3 else 0,
            "zeros": int((col_data == 0).sum()),
            "negatives": int((col_data < 0).sum()),
        }
    return result


# ── Categorical Stats ──────────────────────────────────────────────────────────
def _categorical_stats(df: pd.DataFrame) -> dict:
    """Cardinality and top values for categorical columns."""
    cat_df = df.select_dtypes(exclude=[np.number, "datetime64"])
    if cat_df.empty:
        return {}

    result = {}
    for col in cat_df.columns:
        col_data = df[col].dropna()
        vc = col_data.value_counts()
        result[col] = {
            "unique_count": int(col_data.nunique()),
            "total_count": int(len(col_data)),
            "top_values": vc.head(10).to_dict(),
            "top_value": str(vc.index[0]) if len(vc) > 0 else None,
            "top_value_pct": round(vc.iloc[0] / len(col_data) * 100, 2) if len(vc) > 0 else 0,
            "cardinality_ratio": round(col_data.nunique() / max(len(col_data), 1), 4),
        }
    return result


# ── Correlation Matrix ─────────────────────────────────────────────────────────
def _correlation_matrix(df: pd.DataFrame) -> dict:
    """Pearson correlation matrix for numeric columns."""
    num_df = df.select_dtypes(include=[np.number])
    if num_df.shape[1] < 2:
        return {}
    try:
        corr = num_df.corr(method="pearson").round(4)
        return corr.to_dict()
    except Exception:
        return {}


# ── Outlier Detection ──────────────────────────────────────────────────────────
def _detect_outliers(df: pd.DataFrame) -> dict:
    """
    IQR-based outlier detection for numeric columns.
    Returns count and percentage of outliers per column.
    """
    num_df = df.select_dtypes(include=[np.number])
    result = {}
    for col in num_df.columns:
        col_data = num_df[col].dropna()
        if len(col_data) < 4:
            continue
        q1 = col_data.quantile(0.25)
        q3 = col_data.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = col_data[(col_data < lower) | (col_data > upper)]
        if len(outliers) > 0:
            result[col] = {
                "count": int(len(outliers)),
                "pct": round(len(outliers) / len(col_data) * 100, 2),
                "lower_bound": round(float(lower), 4),
                "upper_bound": round(float(upper), 4),
            }
    return result


# ── Data Quality Score ─────────────────────────────────────────────────────────
def _quality_score(df: pd.DataFrame, profile: dict) -> tuple[int, dict]:
    """
    Compute an overall data quality score (0–100).

    Components:
      - Completeness (40 pts): % of non-missing cells
      - Uniqueness   (20 pts): penalise duplicate rows
      - Consistency  (20 pts): penalise high-outlier columns
      - Validity     (20 pts): penalise high-cardinality categoricals
    """
    n_cells = df.shape[0] * df.shape[1]
    missing_cells = profile["missing"]["total_missing"]
    completeness = max(0, 1 - missing_cells / max(n_cells, 1)) * 40

    dup_pct = df.duplicated().sum() / max(len(df), 1)
    uniqueness = max(0, 1 - dup_pct) * 20

    outlier_cols = len(profile["outliers"])
    num_cols = df.select_dtypes(include=[np.number]).shape[1]
    consistency = max(0, 1 - outlier_cols / max(num_cols, 1)) * 20 if num_cols > 0 else 20

    cat_stats = profile["categorical_stats"]
    high_card = sum(1 for s in cat_stats.values() if s["cardinality_ratio"] > 0.9)
    validity = max(0, 1 - high_card / max(len(cat_stats), 1)) * 20 if cat_stats else 20

    total = round(completeness + uniqueness + consistency + validity)
    breakdown = {
        "Completeness": round(completeness, 1),
        "Uniqueness": round(uniqueness, 1),
        "Consistency": round(consistency, 1),
        "Validity": round(validity, 1),
    }
    return min(total, 100), breakdown


# ── Helper: Schema String for AI Prompt ───────────────────────────────────────
def build_schema_string(df: pd.DataFrame, profile: dict, max_rows: int = 5) -> str:
    """
    Build a concise schema string to inject into AI prompts.
    Includes column names, dtypes, sample values, and key stats.
    """
    lines = [
        f"Dataset shape: {df.shape[0]} rows × {df.shape[1]} columns",
        "",
        "Columns and data types:",
    ]
    for col, dtype in df.dtypes.items():
        sample_vals = df[col].dropna().head(3).tolist()
        lines.append(f"  - {col} ({dtype}): e.g. {sample_vals}")

    lines.append("")
    lines.append(f"Missing values: {profile['missing']['total_missing']} total cells")
    lines.append(f"Duplicate rows: {df.duplicated().sum()}")
    lines.append(f"Data quality score: {profile['quality_score']}/100")

    if profile["numeric_stats"]:
        lines.append("")
        lines.append("Numeric column summaries:")
        for col, s in list(profile["numeric_stats"].items())[:5]:
            lines.append(
                f"  - {col}: mean={s['mean']}, std={s['std']}, "
                f"min={s['min']}, max={s['max']}"
            )

    lines.append("")
    lines.append("Sample rows:")
    lines.append(df.head(max_rows).to_string(index=False))

    return "\n".join(lines)
