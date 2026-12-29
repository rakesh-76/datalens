import streamlit as st

st.set_page_config(page_title="DataLens", layout="wide")

st.title("DataLens")
st.caption("Ask your spreadsheet questions in plain English.")

uploaded = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx"])

if uploaded:
    st.success(f"Received {uploaded.name}")