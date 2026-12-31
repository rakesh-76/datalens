# DataLens

Upload a CSV or Excel file, get a dashboard, and ask questions in plain English.

**Live demo:** https://datalens-askyourdata.streamlit.app/

![Home page](docs/screenshots/home.png)
![Dashboard](docs/screenshots/dashboard.png)

## Features

- Automatic data quality report: missing values, duplicate rows and mixed types
- Starter charts and an interactive chart explorer
- Plain-English questions, with the generated SQL shown
- Charts on request: bar, line, scatter, pie, histogram and box
- Anomaly detection (IQR and Isolation Forest)
- Business insights written from statistics computed in Python
- Downloadable HTML report and charts

## How it works

```
CSV / Excel -> pandas (load, profile) -> dashboard
Question -> column names + sample rows -> LLM -> SQL -> safety check -> DuckDB -> answer
```

The LLM writes the query, and DuckDB computes the numbers. Gemini is the primary model; Groq is used as a backup if a key is configured. A failed query is sent back to the model once to be fixed.

## Safety and privacy

- Only a single `SELECT` statement can run, with file and network access disabled, a row limit, a timeout and a memory limit.
- Column names, sample rows, some category values and computed summaries are sent to the LLM provider. Don't upload sensitive data.

## Accuracy

20 of 20 test questions matched hand-written SQL ([details](docs/accuracy.md)). This is a small set of clear questions on one generated dataset, so expect more mistakes on vague questions or messy data. Check the SQL for anything important.

## Run locally

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/rakesh-76/datalens.git
cd datalens
uv sync
```

Create `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "your-key"
GROQ_API_KEY = "your-key"   # optional
```

```bash
uv run streamlit run src/datalens/app.py
uv run pytest                        # tests
uv run python scripts/evaluate.py    # accuracy check (uses API quota)
```

## Try it with real data

Download [`sample_data/online_retail_sample.xlsx`](sample_data/online_retail_sample.xlsx) and upload it to the live demo. It is a random sample of 10,000 transactions from [Online Retail](https://doi.org/10.24432/C5BW33) by Daqing Chen, UCI Machine Learning Repository ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), with an added `revenue` column (quantity × unit price). The other files in `sample_data/` are generated test data.

## Limitations

- Files up to 25 MB; very large Excel files can take a minute or more to load
- One sheet at a time, with a header row; no joins
- No forecasting
- Follow-up questions don't remember earlier ones

## Tech stack

Python, Streamlit, pandas, DuckDB, Plotly, scikit-learn, Gemini, Groq, pytest, uv
