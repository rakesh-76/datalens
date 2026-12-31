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


def result_chart(result: pd.DataFrame, kind: str | None = None):
    """Chart a query result. Return (figure, message); either can be None."""
    numbers = [c for c in result.columns if column_kind(result[c]) == "number"]
    dates = [c for c in result.columns if column_kind(result[c]) == "date"]
    labels = [c for c in result.columns if c not in numbers]
    requested = kind is not None

    if kind is None:  # choose from the shape of the result
        if len(result) < 2 or len(result.columns) > 3:
            return None, None
        if dates and numbers:
            kind = "line"
        elif len(labels) == 1 and len(numbers) == 1 and len(result) <= 30:
            kind = "bar"
        elif not labels and len(numbers) == 2:
            kind = "scatter"
        else:
            return None, None

    cannot = f"This result can't be drawn as a {kind} chart."
    if result.empty or not numbers:
        return None, cannot if requested else None

    if kind == "histogram":
        return px.histogram(result, x=numbers[-1], nbins=40), None
    if kind == "box":
        return px.box(result, x=labels[0] if labels else None, y=numbers[-1]), None
    if kind == "scatter":
        if len(numbers) < 2:
            return None, cannot
        return px.scatter(result, x=numbers[0], y=numbers[1]), None

    if len(result.columns) < 2:
        return None, cannot
    x = dates[0] if dates else (labels[0] if labels else numbers[0])
    values = [c for c in numbers if c != x]
    if not values:
        return None, cannot
    y = values[0]

    if kind == "pie":
        data = result[[x, y]].dropna(subset=[y]).fillna({x: "Unknown"})
        if (data[y] < 0).any() or data[y].sum() == 0:
            return None, "A pie chart needs positive values."
        if len(data) > 10:
            data = data.sort_values(y, ascending=False)
            other = pd.DataFrame({x: ["Other"], y: [data[y].iloc[9:].sum()]})
            data = pd.concat([data.head(9), other], ignore_index=True)
        return px.pie(data, names=x, values=y), None
    if kind == "line":
        return px.line(result.sort_values(x), x=x, y=y, markers=True), None
    return px.bar(result, x=x, y=y), None
