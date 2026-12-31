"""Measure how often the app's answers match hand-written SQL on the sample data.

Run: uv run python scripts/evaluate.py
"""
import os
import time
import tomllib
from datetime import date
from pathlib import Path

from datalens.llm.client import generate
from datalens.pipeline.load import load_table
from datalens.pipeline.profile import profile
from datalens.pipeline.query import ask, run_sql

ROOT = Path(__file__).resolve().parents[1]
PAUSE_SECONDS = 6  # stay under free-tier rate limits

CASES = [
    ("What is the average sales value?", "SELECT AVG(sales) FROM data"),
    ("What is the total sales?", "SELECT SUM(sales) FROM data"),
    ("How many rows are in the data?", "SELECT COUNT(*) FROM data"),
    ("How many different products are there?", "SELECT COUNT(DISTINCT product) FROM data"),
    ("Which product has the highest total sales?",
     "SELECT product FROM data GROUP BY 1 ORDER BY SUM(sales) DESC LIMIT 1"),
    ("Which product has the lowest total sales?",
     "SELECT product FROM data GROUP BY 1 ORDER BY SUM(sales) LIMIT 1"),
    ("Which region has the most orders? Ignore missing regions.",
     "SELECT region FROM data WHERE region IS NOT NULL GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 1"),
    ("Which product has the second highest sales in the East region?",
     "SELECT product FROM data WHERE region='East' GROUP BY 1 ORDER BY SUM(sales) DESC LIMIT 1 OFFSET 1"),
    ("What is the total sales in the North region?", "SELECT SUM(sales) FROM data WHERE region='North'"),
    ("How many laptop orders are there?", "SELECT COUNT(*) FROM data WHERE product='Laptop'"),
    ("What is the largest single sale?", "SELECT MAX(sales) FROM data"),
    ("What is the median sales value?", "SELECT MEDIAN(sales) FROM data"),
    ("How many orders have no region?", "SELECT COUNT(*) FROM data WHERE region IS NULL"),
    ("What is the total quantity sold?", "SELECT SUM(quantity) FROM data"),
    ("What is the average unit price of a phone?",
     "SELECT AVG(unit_price) FROM data WHERE product='Phone'"),
    ("Total sales for each product",
     "SELECT product, SUM(sales) FROM data GROUP BY 1"),
    ("Number of orders for each region, ignoring missing regions",
     "SELECT region, COUNT(*) FROM data WHERE region IS NOT NULL GROUP BY 1"),
    ("What were the total sales in March 2026?",
     "SELECT SUM(sales) FROM data WHERE month(order_date)=3 AND year(order_date)=2026"),
    ("Which month had the highest total sales? Give the month number.",
     "SELECT month(order_date) FROM data GROUP BY 1 ORDER BY SUM(sales) DESC LIMIT 1"),
    ("How many orders have sales above 100000?", "SELECT COUNT(*) FROM data WHERE sales > 100000"),
]


def matches(expected, actual) -> bool:
    """Same number of rows, and each expected value appears in its own row's answer."""
    if actual is None or len(actual) != len(expected):
        return False

    def same(a, b):
        if isinstance(a, str):
            return a.lower() == str(b).lower()
        if isinstance(b, date):  # a month given as a date
            return a == b.month
        try:
            return abs(float(a) - float(b)) <= 0.01
        except (TypeError, ValueError):
            return False

    rows = actual.values.tolist()
    return all(
        any(all(any(same(value, cell) for cell in row) for value in wanted) for row in rows)
        for wanted in expected.values.tolist()
    )


def keys() -> tuple[str | None, str | None]:
    path = ROOT / ".streamlit" / "secrets.toml"
    secrets = tomllib.loads(path.read_text()) if path.exists() else {}
    get = lambda name: os.getenv(name) or secrets.get(name)
    return get("GEMINI_API_KEY"), get("GROQ_API_KEY")


def main():
    data = (ROOT / "sample_data" / "sales.csv").read_bytes()
    df, _ = profile(load_table(data, "sales.csv"))
    gemini, groq = keys()
    lines, passed = [], 0
    for number, (question, sql) in enumerate(CASES, start=1):
        expected, _ = run_sql(df, sql)
        try:
            answer = ask(df, question, lambda p: generate(p, gemini, groq))
            ok = matches(expected, answer.result)
            note = f"{answer.provider}{', retried' if answer.retried else ''}"
        except Exception as error:  # record the failure and carry on
            ok, note = False, f"{type(error).__name__}: {error}"[:120]
        passed += ok
        lines.append(f"| {number} | {question} | {'pass' if ok else 'FAIL'} | {note} |")
        print(f"{number:2} {'pass' if ok else 'FAIL'}  {question}  ({note})")
        time.sleep(PAUSE_SECONDS)
    summary = f"{passed}/{len(CASES)} correct on {date.today()}"
    print(summary)
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "accuracy.md").write_text(
        f"# Accuracy\n\n{summary}, using `sample_data/sales.csv`.\n\n"
        "| # | Question | Result | Model notes |\n|---|---|---|---|\n" + "\n".join(lines) + "\n"
    )


if __name__ == "__main__":
    main()
