"""Read uploaded CSV and Excel files into clean DataFrames."""
import io
import re

import pandas as pd


class LoadError(Exception):
    """A problem with the file that can be shown to the user."""


def is_excel(filename: str) -> bool:
    return filename.lower().endswith(".xlsx")


def list_sheets(data: bytes, filename: str) -> list[str]:
    """Return sheet names for Excel files, or an empty list for CSV."""
    if not is_excel(filename):
        return []
    try:
        with pd.ExcelFile(io.BytesIO(data), engine="openpyxl") as book:
            return book.sheet_names
    except Exception as exc:
        raise LoadError("Could not open this Excel file. It may be damaged.") from exc


def clean_column_names(columns) -> list[str]:
    """Make names lowercase, query-friendly and unique."""
    seen: set[str] = set()
    result = []
    for position, column in enumerate(columns, start=1):
        # Split CamelCase first, so InvoiceNo becomes invoice_no
        words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(column).strip())
        base = re.sub(r"\W+", "_", words.lower()).strip("_")
        if not base or base.startswith("unnamed"):
            base = f"column_{position}"
        name, n = base, 2
        while name in seen:
            name, n = f"{base}_{n}", n + 1
        seen.add(name)
        result.append(name)
    return result


def _read_csv(data: bytes) -> pd.DataFrame:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            # sep=None lets pandas detect commas, semicolons or tabs
            return pd.read_csv(io.BytesIO(data), encoding=encoding, sep=None, engine="python")
        except UnicodeDecodeError:
            continue
    raise LoadError("Could not read the text encoding. Save the file as UTF-8 and retry.")


def load_table(data: bytes, filename: str, sheet: str | None = None) -> pd.DataFrame:
    try:
        if is_excel(filename):
            df = pd.read_excel(io.BytesIO(data), sheet_name=sheet or 0, engine="openpyxl")
        else:
            df = _read_csv(data)
    except LoadError:
        raise
    except Exception as exc:
        raise LoadError("Could not read this file. Check that it has a header row.") from exc

    # Name first, so unnamed columns keep their original position
    df.columns = clean_column_names(df.columns)
    df = df.dropna(how="all")
    empty = [c for c in df.columns if c.startswith("column_") and df[c].isna().all()]
    df = df.drop(columns=empty).reset_index(drop=True)
    if df.empty:
        raise LoadError("This file or sheet has no data rows.")
    return df
