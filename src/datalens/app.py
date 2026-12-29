import pandas as pd
import streamlit as st

from datalens import qa_section
from datalens.pipeline.charts import starter_charts
from datalens.pipeline.load import LoadError, list_sheets, load_table
from datalens.pipeline.profile import column_summary, profile

st.set_page_config(page_title="DataLens", layout="wide")

st.title("DataLens")
st.caption("Ask your spreadsheet questions in plain English.")


@st.cache_data(show_spinner="Analysing file...", max_entries=5)
def cached_analysis(data: bytes, filename: str, sheet: str | None):
    return profile(load_table(data, filename, sheet))


def date_formats(df: pd.DataFrame) -> dict:
    """Show dates without a 00:00:00 time."""
    formats = {}
    for column in df.select_dtypes(include=["datetime", "datetimetz"]):
        values = df[column].dropna()
        if (values == values.dt.normalize()).all():
            formats[column] = st.column_config.DateColumn(format="YYYY-MM-DD")
    return formats


def show_quality(report):
    st.subheader("Data quality")
    if not (report.duplicate_rows or report.missing or report.mixed):
        st.success("No missing values, duplicate rows or mixed types found.")
    if report.duplicate_rows:
        st.warning(f"{report.duplicate_rows} duplicate rows. They are included in the charts.")
    for column, count in report.missing.items():
        st.warning(f"'{column}' has {count} missing values.")
    for column, bad in report.mixed.items():
        examples = ", ".join(sorted(set(bad))[:5])
        st.warning(
            f"'{column}' has {len(bad)} values that don't match its type ({examples}). "
            "They are treated as missing."
        )
    for note in report.notes:
        st.info(note)


uploaded = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"])

if uploaded:
    data = uploaded.getvalue()
    try:
        sheets = list_sheets(data, uploaded.name)
        sheet = st.selectbox("Sheet", sheets) if len(sheets) > 1 else None
        df, report = cached_analysis(data, uploaded.name, sheet)
    except LoadError as error:
        st.error(str(error))
        st.stop()

    metrics = st.columns(4)
    metrics[0].metric("Rows", f"{len(df):,}")
    metrics[1].metric("Columns", len(df.columns))
    metrics[2].metric("Missing values", f"{sum(report.missing.values()):,}")
    metrics[3].metric("Duplicate rows", f"{report.duplicate_rows:,}")

    show_quality(report)

    with st.expander("Column details and statistics"):
        st.dataframe(column_summary(df), hide_index=True)
        numbers = df.select_dtypes(include="number")
        if not numbers.empty:
            st.dataframe(numbers.describe().T)

    with st.expander("Data preview (first 50 rows)"):
        st.dataframe(df.head(50), hide_index=True, column_config=date_formats(df))

    figures = starter_charts(df)
    if figures:
        st.subheader("Overview charts")
        columns = st.columns(2)
        for index, figure in enumerate(figures):
            columns[index % 2].plotly_chart(figure, key=f"starter_{index}")

    qa_section.render(df, f"{uploaded.file_id}:{sheet}")
