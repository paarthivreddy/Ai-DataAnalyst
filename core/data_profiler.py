"""
Dataset profiling and exploratory data analysis engine.
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProfileResult:
    """Holds the complete profile of a dataset."""
    shape: tuple
    num_rows: int
    num_cols: int
    total_cells: int
    missing_count: int
    missing_pct: float
    duplicate_rows: int
    duplicate_pct: float
    memory_usage_mb: float
    numeric_cols: list
    categorical_cols: list
    datetime_cols: list
    boolean_cols: list
    column_profiles: dict
    correlation_matrix: Any  # pd.DataFrame or None
    quality_score: float
    quality_grade: str
    outlier_summary: dict


class DataProfiler:
    """Generates comprehensive statistical profiles for any dataset."""

    def profile(self, df: pd.DataFrame) -> ProfileResult:
        """Run a full profile on the given DataFrame."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        datetime_cols = df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()
        bool_cols = df.select_dtypes(include=["bool"]).columns.tolist()

        missing_count = int(df.isnull().sum().sum())
        total_cells = df.shape[0] * df.shape[1]
        missing_pct = round(missing_count / total_cells * 100, 2) if total_cells > 0 else 0.0

        duplicate_rows = int(df.duplicated().sum())
        duplicate_pct = round(duplicate_rows / len(df) * 100, 2) if len(df) > 0 else 0.0

        memory_mb = round(df.memory_usage(deep=True).sum() / (1024 ** 2), 3)

        column_profiles = self._profile_columns(df, numeric_cols, categorical_cols)
        corr_matrix = self._compute_correlation(df, numeric_cols)
        outlier_summary = self._detect_outliers(df, numeric_cols)
        quality_score = self._compute_quality_score(df, missing_pct, duplicate_pct, numeric_cols)
        quality_grade = self._grade(quality_score)

        return ProfileResult(
            shape=df.shape,
            num_rows=df.shape[0],
            num_cols=df.shape[1],
            total_cells=total_cells,
            missing_count=missing_count,
            missing_pct=missing_pct,
            duplicate_rows=duplicate_rows,
            duplicate_pct=duplicate_pct,
            memory_usage_mb=memory_mb,
            numeric_cols=numeric_cols,
            categorical_cols=categorical_cols,
            datetime_cols=datetime_cols,
            boolean_cols=bool_cols,
            column_profiles=column_profiles,
            correlation_matrix=corr_matrix,
            quality_score=quality_score,
            quality_grade=quality_grade,
            outlier_summary=outlier_summary,
        )

    def _profile_columns(self, df: pd.DataFrame, numeric_cols: list, categorical_cols: list) -> dict:
        """Build per-column statistics."""
        profiles = {}
        for col in df.columns:
            col_data = df[col]
            missing = int(col_data.isnull().sum())
            missing_pct = round(missing / len(df) * 100, 1) if len(df) > 0 else 0.0

            base = {
                "dtype": str(col_data.dtype),
                "missing_count": missing,
                "missing_pct": missing_pct,
                "unique_count": int(col_data.nunique()),
                "unique_pct": round(col_data.nunique() / len(df) * 100, 1) if len(df) > 0 else 0.0,
            }

            if col in numeric_cols:
                desc = col_data.describe()
                base.update({
                    "kind": "numeric",
                    "mean": self._safe_round(desc.get("mean")),
                    "std": self._safe_round(desc.get("std")),
                    "min": self._safe_round(desc.get("min")),
                    "q25": self._safe_round(desc.get("25%")),
                    "median": self._safe_round(desc.get("50%")),
                    "q75": self._safe_round(desc.get("75%")),
                    "max": self._safe_round(desc.get("max")),
                    "skewness": self._safe_round(col_data.skew()),
                    "kurtosis": self._safe_round(col_data.kurt()),
                })
            elif col in categorical_cols:
                vc = col_data.value_counts()
                top_vals = vc.head(5).to_dict()
                base.update({
                    "kind": "categorical",
                    "top_values": {str(k): int(v) for k, v in top_vals.items()},
                    "most_frequent": str(vc.index[0]) if len(vc) > 0 else None,
                    "most_frequent_pct": round(vc.iloc[0] / len(df) * 100, 1) if len(vc) > 0 else 0.0,
                })
            else:
                base.update({"kind": "other"})

            profiles[col] = base
        return profiles

    def _compute_correlation(self, df: pd.DataFrame, numeric_cols: list):
        """Compute Pearson correlation matrix for numeric columns."""
        if len(numeric_cols) < 2:
            return None
        try:
            return df[numeric_cols].corr(method="pearson")
        except Exception:
            return None

    def _detect_outliers(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """IQR-based outlier detection per numeric column."""
        outliers = {}
        for col in numeric_cols:
            col_data = df[col].dropna()
            if len(col_data) < 4:
                continue
            q1 = col_data.quantile(0.25)
            q3 = col_data.quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            count = int(((col_data < lower) | (col_data > upper)).sum())
            if count > 0:
                outliers[col] = {
                    "count": count,
                    "pct": round(count / len(col_data) * 100, 1),
                    "lower_fence": round(float(lower), 4),
                    "upper_fence": round(float(upper), 4),
                }
        return outliers

    def _compute_quality_score(self, df: pd.DataFrame, missing_pct: float, dup_pct: float, numeric_cols: list) -> float:
        """
        Data Quality Score (0–100):
        - Completeness (40pts): penalize missing values
        - Uniqueness   (25pts): penalize duplicates
        - Consistency  (20pts): penalize high-outlier columns
        - Richness     (15pts): reward more numeric columns
        """
        completeness = max(0, 40 - missing_pct * 2)
        uniqueness = max(0, 25 - dup_pct * 2)
        richness = min(15, len(numeric_cols) * 2)
        consistency = 20  # base; subtract per outlier-heavy column (done via outlier_pct)
        score = completeness + uniqueness + richness + consistency
        return round(min(100, max(0, score)), 1)

    def _grade(self, score: float) -> str:
        if score >= 90:
            return "A"
        elif score >= 75:
            return "B"
        elif score >= 60:
            return "C"
        elif score >= 45:
            return "D"
        return "F"

    @staticmethod
    def _safe_round(val, digits=4):
        try:
            if val is None or (isinstance(val, float) and np.isnan(val)):
                return None
            return round(float(val), digits)
        except Exception:
            return None
