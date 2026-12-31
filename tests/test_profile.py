import pandas as pd

from datalens.pipeline.charts import pick_measure, starter_charts
from datalens.pipeline.profile import column_kind, profile


def test_mixed_values_duplicates_and_missing_are_reported():
    df = pd.DataFrame({"qty": [1] * 19 + ["two"], "region": [None] + ["N"] * 19})
    typed, report = profile(df)
    assert column_kind(typed["qty"]) == "number"
    assert report.mixed == {"qty": ["two"]}
    assert report.missing == {"region": 1}
    assert report.duplicate_rows == 17


def test_iso_and_day_first_dates():
    df = pd.DataFrame({"a": ["2026-02-03", "2026-12-25"], "b": ["03/02/2026", "25/12/2026"]})
    typed, _ = profile(df)
    assert typed["a"][0] == pd.Timestamp("2026-02-03")
    assert typed["b"][0] == pd.Timestamp("2026-02-03")


def test_codes_stay_text_and_comma_numbers_convert():
    typed, _ = profile(pd.DataFrame({"code": ["007", "010"], "amt": ["1,200", "3,45,000"]}))
    assert column_kind(typed["code"]) == "text"
    assert typed["amt"].tolist() == [1200, 345000]


def test_starter_charts_skip_ids():
    df = pd.DataFrame({
        "order_id": [1, 2, 3],
        "order_date": ["2026-01-01", "2026-03-01", "2026-05-01"],
        "product": ["A", "B", "A"],
        "sales": [10, 20, 30],
    })
    typed, _ = profile(df)
    assert pick_measure(typed) == "sales"
    assert len(starter_charts(typed)) == 3


def test_codes_with_letters_are_not_flagged():
    typed, report = profile(pd.DataFrame({"invoice_no": [536365] * 19 + ["C536379"]}))
    assert column_kind(typed["invoice_no"]) == "text" and not report.mixed
