"""
utils/loader.py
===============
Handles file validation, loading, and metadata extraction.
Supports CSV and XLSX files up to 50 MB.
"""

import io
import os
from dataclasses import dataclass, field
from typing import Optional

import chardet
import pandas as pd
import numpy as np


# ── Constants ─────────────────────────────────────────────────────────────────
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


# ── DatasetInfo dataclass ──────────────────────────────────────────────────────
@dataclass
class DatasetInfo:
    filename: str
    file_extension: str
    file_size_mb: float
    num_rows: int
    num_cols: int
    columns: list
    dtypes: dict
    missing_values: dict
    missing_pct: dict
    duplicate_rows: int
    memory_usage_mb: float
    numeric_cols: list = field(default_factory=list)
    categorical_cols: list = field(default_factory=list)
    datetime_cols: list = field(default_factory=list)


# ── Validation ─────────────────────────────────────────────────────────────────
def validate_file(uploaded_file) -> tuple[bool, str]:
    """
    Validate uploaded file for type and size.

    Args:
        uploaded_file: Streamlit UploadedFile object.

    Returns:
        (is_valid: bool, error_message: str)
    """
    if uploaded_file is None:
        return False, "No file provided."

    # Check extension
    filename = uploaded_file.name
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, (
            f"❌ Unsupported file type '{ext}'. "
            f"Please upload a CSV or Excel (.xlsx / .xls) file."
        )

    # Check file size
    file_bytes = uploaded_file.getvalue()
    size_bytes = len(file_bytes)
    if size_bytes > MAX_FILE_SIZE_BYTES:
        size_mb = size_bytes / (1024 * 1024)
        return False, (
            f"❌ File too large ({size_mb:.1f} MB). "
            f"Maximum allowed size is {MAX_FILE_SIZE_MB} MB."
        )

    if size_bytes == 0:
        return False, "❌ The uploaded file is empty."

    return True, ""


# ── Loading ────────────────────────────────────────────────────────────────────
def load_dataframe(uploaded_file, override_name: str = None) -> tuple:
    """
    Load an uploaded file or raw file object into a Pandas DataFrame.

    Args:
        uploaded_file: Streamlit UploadedFile OR a file opened with open().
        override_name:  Use this filename instead of uploaded_file.name
                        (required when passing open() handles).

    Returns:
        (df, dataset_info, error_message)
    """
    # Resolve filename
    if override_name:
        filename = override_name
    elif hasattr(uploaded_file, "name"):
        filename = os.path.basename(uploaded_file.name)
    else:
        filename = "dataset.csv"

    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return None, None, f"❌ Unsupported file type '{ext}'."

    # Read bytes
    if hasattr(uploaded_file, "getvalue"):
        file_bytes = uploaded_file.getvalue()
    else:
        file_bytes = uploaded_file.read()

    size_mb = round(len(file_bytes) / (1024 * 1024), 3)

    if len(file_bytes) == 0:
        return None, None, "❌ The file is empty."

    try:
        if ext == ".csv":
            df = _load_csv(file_bytes)
        else:
            df = _load_excel(file_bytes)
    except Exception as e:
        return None, None, f"❌ Failed to parse file: {str(e)}"

    if df is None or df.empty:
        return None, None, "❌ The file contains no data."

    df = _sanitize_columns(df)
    dataset_info = _build_dataset_info(df, filename, ext, size_mb)
    return df, dataset_info, ""


def _load_csv(file_bytes: bytes) -> pd.DataFrame:
    """Detect encoding and parse CSV."""
    detected = chardet.detect(file_bytes)
    encoding = detected.get("encoding", "utf-8") or "utf-8"
    try:
        df = pd.read_csv(io.BytesIO(file_bytes), encoding=encoding)
    except UnicodeDecodeError:
        df = pd.read_csv(io.BytesIO(file_bytes), encoding="latin-1")
    return df


def _load_excel(file_bytes: bytes) -> pd.DataFrame:
    """Parse first sheet of Excel file."""
    return pd.read_excel(io.BytesIO(file_bytes), engine="openpyxl")


def _sanitize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace and standardise column names."""
    df.columns = [
        str(c).strip().replace(" ", "_").replace("-", "_")
        for c in df.columns
    ]
    # Remove completely unnamed columns
    df = df.loc[:, ~df.columns.str.match(r"^Unnamed")]
    return df


def _classify_columns(df: pd.DataFrame) -> tuple[list, list, list]:
    """Classify columns into numeric, categorical, datetime."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    datetime_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()

    # Try to parse object columns as datetime
    for col in df.select_dtypes(include=["object"]).columns:
        if col in datetime_cols:
            continue
        sample = df[col].dropna().head(50).astype(str)
        try:
            parsed = pd.to_datetime(sample, errors="coerce")
            if parsed.notna().mean() > 0.7:
                datetime_cols.append(col)
        except Exception:
            pass

    categorical_cols = [
        c for c in df.columns
        if c not in numeric_cols and c not in datetime_cols
    ]
    return numeric_cols, categorical_cols, datetime_cols


def _build_dataset_info(
    df: pd.DataFrame,
    filename: str,
    ext: str,
    size_mb: float,
) -> DatasetInfo:
    """Build DatasetInfo dataclass from loaded DataFrame."""
    missing = df.isnull().sum().to_dict()
    missing_pct = {
        col: round(val / len(df) * 100, 2) for col, val in missing.items()
    }
    numeric_cols, categorical_cols, datetime_cols = _classify_columns(df)
    memory_mb = round(df.memory_usage(deep=True).sum() / (1024 * 1024), 3)

    return DatasetInfo(
        filename=filename,
        file_extension=ext,
        file_size_mb=size_mb,
        num_rows=len(df),
        num_cols=len(df.columns),
        columns=df.columns.tolist(),
        dtypes={col: str(dtype) for col, dtype in df.dtypes.items()},
        missing_values=missing,
        missing_pct=missing_pct,
        duplicate_rows=int(df.duplicated().sum()),
        memory_usage_mb=memory_mb,
        numeric_cols=numeric_cols,
        categorical_cols=categorical_cols,
        datetime_cols=datetime_cols,
    )


# ── Quick Stats for Display ────────────────────────────────────────────────────
def get_quick_stats(df: pd.DataFrame, info: DatasetInfo) -> dict:
    """Return a dict of KPI stats for dashboard cards."""
    total_missing = sum(info.missing_values.values())
    return {
        "Total Records": f"{info.num_rows:,}",
        "Total Columns": str(info.num_cols),
        "Missing Values": f"{total_missing:,}",
        "Duplicate Rows": f"{info.duplicate_rows:,}",
        "Numeric Features": str(len(info.numeric_cols)),
        "Categorical Features": str(len(info.categorical_cols)),
        "File Size": f"{info.file_size_mb} MB",
        "Memory Usage": f"{info.memory_usage_mb} MB",
    }
