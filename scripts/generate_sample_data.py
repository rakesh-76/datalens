"""Create sample sales files with known problems, for testing DataLens."""
import json
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)  # same data on every run
OUT = Path(__file__).resolve().parents[1] / "sample_data"
OUT.mkdir(exist_ok=True)

PRICES = {"Laptop": 55000, "Phone": 25000, "Monitor": 12000, "Keyboard": 1500, "Mouse": 700}
REGIONS = ["North", "South", "East", "West"]

rows = []
for i in range(1, 501):
    product = random.choice(list(PRICES))
    quantity = random.randint(1, 5)
    rows.append({
        "order_id": i,
        "order_date": date(2026, 1, 1) + timedelta(days=random.randint(0, 364)),
        "region": random.choice(REGIONS),
        "product": product,
        "quantity": quantity,
        "unit_price": PRICES[product],
        "sales": quantity * PRICES[product],
    })
df = pd.DataFrame(rows)

# Planted problems, each on different rows
picked = random.sample(range(500), 33)
null_rows, mixed_rows, outlier_rows, dup_rows = (
    picked[:15], picked[15:20], picked[20:23], picked[23:])

df.loc[null_rows, "region"] = None
for r in outlier_rows:
    df.loc[r, "quantity"] = 200
    df.loc[r, "sales"] = 200 * df.loc[r, "unit_price"]
df["quantity"] = df["quantity"].astype(object)
df.loc[mixed_rows, "quantity"] = "two"
df = pd.concat([df, df.loc[dup_rows]], ignore_index=True)

targets = pd.DataFrame({"region": REGIONS, "target": [2_000_000, 2_500_000, 1_800_000, 2_200_000]})

df.to_csv(OUT / "sales.csv", index=False)
with pd.ExcelWriter(OUT / "sales.xlsx", engine="openpyxl") as writer:
    df.to_excel(writer, sheet_name="Orders", index=False)
    targets.to_excel(writer, sheet_name="Targets", index=False)

clean = df.drop_duplicates()
answers = {
    "rows": len(df),
    "duplicate_rows": int(df.duplicated().sum()),
    "null_regions": int(df["region"].isna().sum()),
    "text_values_in_quantity": int((df["quantity"] == "two").sum()),
    "outlier_order_ids": sorted(int(r) + 1 for r in outlier_rows),
    "average_sales_without_duplicates": round(float(clean["sales"].mean()), 2),
    "top_product_without_duplicates": clean.groupby("product")["sales"].sum().idxmax(),
}
(OUT / "expected_answers.json").write_text(json.dumps(answers, indent=2))
print(json.dumps(answers, indent=2))
