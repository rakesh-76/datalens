"""Detect column types and data quality problems."""
import re
from dataclasses import dataclass, field

import pandas as pd

THRESHOLD = 0.9  # share of values that must parse before a column changes type
ID_NAME = re.compile(r"(^|_)(id|no|code)$")
NUMBER_WITH_COMMAS = re.compile(r"^-?\d{1,3}(,\d{2,3})+(\.\d+)?$")
DATE_LIKE = re.compile(r"^(\d{1,4})[-/.](\d{1,2})[-/.]\d{1,4}")


@dataclass
class Report:
    duplicate_rows: int = 0
    missing: dict[str, int] = field(default_factory=dict)
    mixed: dict[str, list[str]] = field(default_factory=dict)  # column -> bad values
    notes: list[str] = field(default_factory=list)


def _as_number(values: pd.Series) -> pd.Series:
    text = values.astype(str).str.strip()
    if text.str.match(r"^0\d").any():  # codes like 007 must stay text
        return pd.Series(float("nan"), index=values.index)
    commas = text.str.match(NUMBER_WITH_COMMAS)
    text = text.where(~commas, text.str.replace(",", ""))
    return pd.to_numeric(text, errors="coerce")


def _as_date(values: pd.Series) -> tuple[pd.Series, bool]:
    """Parse text dates. Also report whether day/month order was a guess."""
    text = values.astype(str).str.strip()
    parts = text.str.extract(DATE_LIKE)
    if parts[0].notna().mean() < THRESHOLD:
        return pd.Series(pd.NaT, index=values.index), False
    first = pd.to_numeric(parts[0], errors="coerce")
    second = pd.to_numeric(parts[1], errors="coerce")
    if (first > 31).mean() >= THRESHOLD:  # year first
        return pd.to_datetime(text, errors="coerce", format="mixed"), False
    day_first = not (second > 12).any()
    guessed = day_first and not (first > 12).any()
    parsed = pd.to_datetime(text, errors="coerce", format="mixed", dayfirst=day_first)
    return parsed, guessed


def profile(df: pd.DataFrame) -> tuple[pd.DataFrame, Report]:
    """Return a typed copy of the data and a report on the original."""
    report = Report(
        duplicate_rows=int(df.duplicated().sum()),
        missing={c: int(n) for c, n in df.isna().sum().items() if n},
    )
    typed = df.copy()
    for column in df.columns:
        series = df[column]
        if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
            continue
        values = series.dropna()
        if values.empty:
            continue

        # IDs and codes such as 'C536379' are labels, not numbers with errors
        if ID_NAME.search(str(column)) and _as_number(values).isna().any():
            typed[column] = series.where(series.isna(), series.astype(str))
            continue

        parsed = _as_number(values)
        if parsed.notna().mean() < THRESHOLD:
            parsed, guessed = _as_date(values)
            if parsed.notna().mean() < THRESHOLD:
                typed[column] = series.where(series.isna(), series.astype(str))
                continue
            if guessed:
                report.notes.append(f"'{column}': dates were read as day/month/year.")

        bad = values[parsed.isna()]
        if len(bad):
            report.mixed[column] = [str(v) for v in bad]
        typed[column] = parsed.reindex(df.index)
    return typed, report


def column_kind(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    return "text"


def column_summary(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "column": list(df.columns),
            "type": [column_kind(df[c]) for c in df.columns],
            "missing": [int(df[c].isna().sum()) for c in df.columns],
            "unique": [int(df[c].nunique()) for c in df.columns],
        }
    )
