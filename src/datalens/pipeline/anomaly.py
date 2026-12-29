"""Find unusual values (IQR) and unusual rows (Isolation Forest)."""
import pandas as pd
from sklearn.ensemble import IsolationForest

from datalens.pipeline.charts import _is_id
from datalens.pipeline.profile import column_kind

IQR_FACTOR = 3.0  # 3 flags only extreme values; 1.5 is much noisier
MAX_UNUSUAL_ROWS = 10

METHOD = (
    "Extreme values: more than 3 times the interquartile range outside the middle 50% "
    "of a column. Unusual combinations: the rows Isolation Forest scores as most "
    "isolated across the number columns. Duplicate rows are ignored."
)


def numeric_columns(df: pd.DataFrame) -> list[str]:
    return [
        c for c in df.columns
        if column_kind(df[c]) == "number" and not _is_id(df, c) and df[c].nunique() > 1
    ]


def extreme_values(df: pd.DataFrame) -> pd.DataFrame:
    """Rows with at least one value far outside the usual range, with the reason."""
    data = df.drop_duplicates()
    reasons: dict = {}
    for column in numeric_columns(data):
        q1, q3 = data[column].quantile([0.25, 0.75])
        spread = q3 - q1
        if not spread > 0:
            continue
        low, high = q1 - IQR_FACTOR * spread, q3 + IQR_FACTOR * spread
        for index, value in data[column][(data[column] < low) | (data[column] > high)].items():
            side = "high" if value > high else "low"
            reasons.setdefault(index, []).append(f"{column} is unusually {side} ({value:,.10g})")
    found = data.loc[list(reasons)].copy()
    found.insert(0, "why", ["; ".join(r) for r in reasons.values()])
    return found


def unusual_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Rows whose combination of numbers is rare."""
    data = df.drop_duplicates()
    columns = numeric_columns(data)
    if len(columns) < 2 or len(data) < 20:
        return data.iloc[0:0]
    values = data[columns].astype(float)
    values = values.fillna(values.median())
    model = IsolationForest(random_state=42).fit(values)
    scores = pd.Series(model.score_samples(values), index=data.index)
    count = min(MAX_UNUSUAL_ROWS, max(1, len(data) // 50))
    return data.loc[scores.nsmallest(count).index]
