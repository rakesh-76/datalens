import streamlit as st

from datalens.pipeline.load import LoadError, list_sheets, load_table

st.set_page_config(page_title="DataLens", layout="wide")

st.title("DataLens")
st.caption("Ask your spreadsheet questions in plain English.")


@st.cache_data(show_spinner="Reading file...", max_entries=5)
def cached_load(data: bytes, filename: str, sheet: str | None):
    return load_table(data, filename, sheet)


uploaded = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"])

if uploaded:
    data = uploaded.getvalue()
    try:
        sheets = list_sheets(data, uploaded.name)
        sheet = st.selectbox("Sheet", sheets) if len(sheets) > 1 else None
        df = cached_load(data, uploaded.name, sheet)
    except LoadError as error:
        st.error(str(error))
        st.stop()

    rows, cols = st.columns(2)
    rows.metric("Rows", f"{len(df):,}")
    cols.metric("Columns", len(df.columns))
    st.subheader("Preview")
    st.dataframe(df.head(50), hide_index=True)
