"""
Secure file validation and dataset loading module.
"""

import io
import os
import chardet
import pandas as pd
from dataclasses import dataclass, field
from typing import Optional
from config.settings import SUPPORTED_EXTENSIONS, MAX_FILE_SIZE_BYTES


@dataclass
class DatasetInfo:
    """Structured container for a loaded dataset."""
    df: pd.DataFrame
    filename: str
    file_extension: str
    file_size_bytes: int
    num_rows: int
    num_cols: int
    column_names: list
    dtypes: dict
    load_errors: list = field(default_factory=list)

    @property
    def file_size_mb(self) -> float:
        return round(self.file_size_bytes / (1024 * 1024), 2)

    @property
    def shape_str(self) -> str:
        return f"{self.num_rows:,} rows × {self.num_cols} columns"


class DataLoader:
    """Handles secure loading and validation of uploaded datasets."""

    ALLOWED_MIME_TYPES = {
        ".csv": ["text/csv", "application/csv", "text/plain"],
        ".xlsx": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"],
        ".xls": ["application/vnd.ms-excel"],
    }

    def __init__(self):
        self.errors = []

    def validate_file(self, uploaded_file) -> tuple[bool, str]:
        """
        Validate uploaded file for type, size, and basic integrity.
        Returns (is_valid, error_message).
        """
        # Check file extension
        filename = uploaded_file.name
        ext = os.path.splitext(filename)[-1].lower()

        if ext not in SUPPORTED_EXTENSIONS:
            return False, f"❌ Unsupported file type '{ext}'. Allowed: {', '.join(SUPPORTED_EXTENSIONS)}"

        # Check file size
        file_bytes = uploaded_file.getvalue()
        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            size_mb = len(file_bytes) / (1024 * 1024)
            return False, f"❌ File too large ({size_mb:.1f} MB). Maximum allowed: 50 MB."

        # Check non-empty
        if len(file_bytes) == 0:
            return False, "❌ Uploaded file is empty."

        return True, ""

    def load(self, uploaded_file) -> Optional[DatasetInfo]:
        """
        Load and parse an uploaded file into a DatasetInfo object.
        Returns None if loading fails.
        """
        self.errors = []
        filename = uploaded_file.name
        ext = os.path.splitext(filename)[-1].lower()
        file_bytes = uploaded_file.getvalue()

        try:
            if ext == ".csv":
                df = self._load_csv(file_bytes)
            elif ext in [".xlsx", ".xls"]:
                df = self._load_excel(file_bytes)
            else:
                self.errors.append(f"Unsupported extension: {ext}")
                return None

            if df is None or df.empty:
                self.errors.append("Dataset is empty after loading.")
                return None

            # Sanitize column names
            df = self._sanitize_columns(df)

            return DatasetInfo(
                df=df,
                filename=filename,
                file_extension=ext,
                file_size_bytes=len(file_bytes),
                num_rows=len(df),
                num_cols=len(df.columns),
                column_names=list(df.columns),
                dtypes={col: str(dtype) for col, dtype in df.dtypes.items()},
                load_errors=self.errors.copy(),
            )

        except Exception as e:
            self.errors.append(f"Failed to parse file: {str(e)}")
            return None

    def _load_csv(self, file_bytes: bytes) -> Optional[pd.DataFrame]:
        """Detect encoding and parse CSV."""
        detected = chardet.detect(file_bytes)
        encoding = detected.get("encoding", "utf-8") or "utf-8"

        for enc in [encoding, "utf-8", "latin-1", "cp1252"]:
            try:
                return pd.read_csv(
                    io.BytesIO(file_bytes),
                    encoding=enc,
                    on_bad_lines="warn",
                    low_memory=False,
                )
            except (UnicodeDecodeError, Exception):
                continue

        self.errors.append("Could not decode CSV with any known encoding.")
        return None

    def _load_excel(self, file_bytes: bytes) -> Optional[pd.DataFrame]:
        """Parse Excel file, using the first non-empty sheet."""
        try:
            xl = pd.ExcelFile(io.BytesIO(file_bytes))
            for sheet in xl.sheet_names:
                df = xl.parse(sheet)
                if not df.empty:
                    return df
            self.errors.append("All Excel sheets are empty.")
            return None
        except Exception as e:
            self.errors.append(f"Excel parse error: {e}")
            return None

    def _sanitize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean column names: strip whitespace, handle duplicates."""
        df.columns = [str(c).strip() for c in df.columns]
        # Handle duplicate column names
        seen = {}
        new_cols = []
        for col in df.columns:
            if col in seen:
                seen[col] += 1
                new_cols.append(f"{col}_{seen[col]}")
            else:
                seen[col] = 0
                new_cols.append(col)
        df.columns = new_cols

        # Drop fully empty columns and rows
        df = df.dropna(axis=1, how="all")
        df = df.dropna(axis=0, how="all")
        df = df.reset_index(drop=True)
        return df
