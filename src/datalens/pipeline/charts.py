"""Pick a few sensible starter charts from the column types."""
import re

import pandas as pd
import plotly.express as px

from datalens.pipeline.profile import column_kind

ADDITIVE = ("sales", "revenue", "amount", "total", "profit", "quantity")


def _is_id(df: pd.DataFrame, column: str) -> bool:
    if re.search(r"(^|_)(id|no|code|zip|pincode)$", column):
        return True
    series = df[column].dropna()
    return (
        len(series) > 20
        and pd.api.types.is_integer_dtype(series)
        and series.is_unique
        and series.is_monotonic_increasing
    )


def pick_measure(df: pd.DataFrame) -> str | None:
    numbers = [c for c in df.columns if column_kind(df[c]) == "number" and not _is_id(df, c)]
    for word in ADDITIVE:
        for column in numbers:
            if word in column:
                return column
    return numbers[0] if numbers else None


def pick_categories(df: pd.DataFrame) -> list[str]:
    found = [
        c for c in df.columns
        if column_kind(df[c]) in ("text", "boolean") and 2 <= df[c].nunique() <= 50
    ]
    # Product-like columns first
    found.sort(key=lambda c: not any(w in c for w in ("product", "category", "item")))
    return found[:2]


def starter_charts(df: pd.DataFrame) -> list:
    figures = []
    measure = pick_measure(df)
    # Adding up sales makes sense; adding up ages or prices does not
    how = "sum" if measure and any(w in measure for w in ADDITIVE) else "mean"
    label = "Total" if how == "sum" else "Average"
    dates = [c for c in df.columns if column_kind(df[c]) == "date"]

    if dates and measure:
        date = dates[0]
        data = df.dropna(subset=[date])
        monthly = (data[date].max() - data[date].min()).days > 60
        period = data[date].dt.to_period("M" if monthly else "D").dt.to_timestamp()
        trend = data.groupby(period)[measure].agg(how).reset_index()
        figures.append(px.line(
            trend, x=date, y=measure, markers=True,
            title=f"{label} {measure} by {'month' if monthly else 'day'}",
        ))

    for category in pick_categories(df):
        if measure:
            top = df.groupby(category)[measure].agg(how).nlargest(10).reset_index()
            y, title = measure, f"{label} {measure} by {category}"
        else:
            top = df[category].value_counts().head(10).reset_index()
            y, title = "count", f"Rows by {category}"
        figures.append(px.bar(top, x=category, y=y, title=title))

    if measure and df[measure].notna().any():
        # A log scale keeps a few huge values from hiding everything else
        skewed = df[measure].max() > 10 * abs(df[measure].median())
        title = f"Distribution of {measure}" + (" (log scale)" if skewed else "")
        figures.append(px.histogram(df, x=measure, nbins=40, log_y=bool(skewed), title=title))
    return figures
