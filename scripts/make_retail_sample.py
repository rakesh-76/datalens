"""Make a small sample of the UCI Online Retail dataset (CC BY 4.0).

Run: uv run python scripts/make_retail_sample.py "path/to/Online Retail.xlsx"
"""
import sys
from pathlib import Path

import pandas as pd

ROWS = 10_000
OUT = Path(__file__).resolve().parents[1] / "sample_data" / "online_retail_sample.xlsx"
NAMES = {
    "InvoiceNo": "invoice_no", "StockCode": "stock_code", "Description": "description",
    "Quantity": "quantity", "InvoiceDate": "invoice_date", "UnitPrice": "unit_price",
    "CustomerID": "customer_id", "Country": "country",
}

df = pd.read_excel(sys.argv[1]).rename(columns=NAMES)
sample = df.sample(min(ROWS, len(df)), random_state=42).sort_values("invoice_date")
# Added column: the original file has no line total
sample["revenue"] = (sample["quantity"] * sample["unit_price"]).round(2)
OUT.parent.mkdir(exist_ok=True)
sample.to_excel(OUT, sheet_name="Sales", index=False)
print(f"Saved {len(sample):,} rows to {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")
