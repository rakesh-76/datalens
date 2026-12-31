import pandas as pd
import plotly.express as px
import streamlit as st

from datalens import qa_section, ui
from datalens.pipeline.charts import ADDITIVE, pick_categories, pick_measure, starter_charts
from datalens.pipeline.load import LoadError, list_sheets, load_table
from datalens.pipeline.profile import column_kind, column_summary, profile
from datalens.pipeline.report import build_report

st.set_page_config(page_title="DataLens", layout="wide")
ui.inject()
state = st.session_state


def reset():
    for key in ("file", "analysis", "history", "pending"):
        state.pop(key, None)
    state.upload_round = state.get("upload_round", 0) + 1


def landing():
    ui.hero()
    uploaded = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"],
                                key=f"upload_{state.get('upload_round', 0)}")
    if uploaded:
        state.file = (uploaded.name, uploaded.getvalue(), uploaded.file_id)
        st.rerun()


def analyse(data: bytes, name: str, sheet, key: str):
    """Load once per file and sheet, showing progress."""
    if state.get("analysis", (None,))[0] != key:
        bar = st.progress(10, "Reading your file")
        raw = load_table(data, name, sheet)
        bar.progress(50, "Checking data quality")
        df, report = profile(raw)
        bar.progress(80, "Building your dashboard")
        state.analysis = (key, df, report, starter_charts(df))
        state.history = []
        bar.empty()
    return state.analysis[1:]


def tiles(df, report):
    items = [("Rows", f"{len(df):,}"), ("Columns", str(len(df.columns)))]
    measure = pick_measure(df)
    if measure:
        if any(word in measure for word in ADDITIVE):
            items.append((f"Total {measure}", f"{df[measure].sum():,.0f}"))
        items.append((f"Average {measure}", f"{df[measure].mean():,.2f}"))
    issues = report.duplicate_rows + sum(report.missing.values()) + sum(map(len, report.mixed.values()))
    items.append(("Quality issues", f"{issues:,}"))
    ui.kpis(items)


def explorer(df):
    """A chart the user controls."""
    numbers = [c for c in df.columns if column_kind(df[c]) == "number"]
    groups = pick_categories(df)
    groups += [c for c in df.columns if column_kind(df[c]) == "text" and c not in groups
               and df[c].nunique() <= 50]
    if not (numbers and groups):
        return
    st.subheader("Explore")
    a, b, c, d = st.columns(4)
    group = a.selectbox("Group by", groups)
    value = b.selectbox("Value", numbers, index=numbers.index(pick_measure(df) or numbers[0]))
    how = c.selectbox("Calculate", ["sum", "mean", "max", "count"])
    kind = d.selectbox("Chart", ["bar", "pie"])
    data = df.groupby(group, dropna=False)[value].agg(how).reset_index(name="result").nlargest(15, "result")
    data = data.fillna({group: "Unknown"})
    title = f"{how.title()} of {value} by {group}"
    if kind == "pie" and (data["result"] >= 0).all():
        figure = px.pie(data, names=group, values="result", hole=0.55, title=title)
    else:
        figure = px.bar(data, x=group, y="result", title=title)
    with st.container(key="card_explore"):
        ui.plot(figure, "explore")


def dashboard():
    name, data, file_id = state.file
    topbar = st.container(key="topbar")
    try:
        sheets = list_sheets(data, name)
        with topbar:
            brand, picker, upload, download = st.columns(
                [7.6, 1.2, 1.4, 1.4], vertical_alignment="center")
        brand.markdown('<div class="brand">DataLens</div>', unsafe_allow_html=True)
        sheet = None
        if len(sheets) > 1:
            sheet = picker.selectbox("Sheet", sheets, label_visibility="collapsed")
        upload.button("Upload another file", on_click=reset, width="stretch")
        df, report, figures = analyse(data, name, sheet, f"{file_id}:{sheet}")
    except LoadError as error:
        st.error(str(error))
        st.button("Try another file", on_click=reset)
        return

    st.title(name.rsplit(".", 1)[0].replace("_", " ").title())
    tiles(df, report)

    st.subheader("Overview")
    columns = st.columns(2)
    for i, figure in enumerate(figures):
        with columns[i % 2].container(key=f"card_{i}"):
            ui.plot(figure, f"starter_{i}", i)
    explorer(df)

    with st.expander("Data quality, columns and preview"):
        for column, count in report.missing.items():
            st.warning(f"'{column}' has {count} missing values.")
        for column, bad in report.mixed.items():
            st.warning(f"'{column}' has {len(bad)} mismatched values: {', '.join(sorted(set(bad))[:5])}")
        if report.duplicate_rows:
            st.warning(f"{report.duplicate_rows} duplicate rows (included in the charts).")
        for note in report.notes:
            st.info(note)
        st.dataframe(column_summary(df), hide_index=True)
        dates = {c: st.column_config.DateColumn(format="YYYY-MM-DD")
                 for c in df.columns if column_kind(df[c]) == "date"}
        st.dataframe(df.head(50), hide_index=True, column_config=dates)

    qa_section.render(df)

    styled = [ui.style(f, i) for i, f in enumerate(figures)]
    download.download_button(
        "Download report",
        build_report(name, len(df), len(df.columns), report, styled, state.get("history", [])),
        "datalens_report.html", "text/html", width="stretch",
    )


if "file" in state:
    dashboard()
else:
    landing()
