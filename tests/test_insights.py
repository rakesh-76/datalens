import pandas as pd

from datalens.pipeline.anomaly import extreme_values, unusual_rows
from datalens.pipeline.insights import compute_facts, summarise

DF = pd.DataFrame({
    "product": ["A", "B"] * 30,
    "quantity": [1, 2, 3, 4, 5] * 11 + [1, 2, 3, 4, 200],
    "sales": [10, 20, 30, 40, 50] * 11 + [10, 20, 30, 40, 2000],
})


def test_extreme_value_is_found_with_a_reason():
    found = extreme_values(DF)
    assert list(found.index) == [59]
    assert "quantity is unusually high" in found["why"].iloc[0]


def test_unusual_rows_include_the_outlier():
    varied = pd.DataFrame({"a": [i * 7 % 59 for i in range(59)] + [900],
                           "b": [i * 11 % 59 for i in range(59)] + [-900]})
    assert 59 in unusual_rows(varied).index


def test_facts_are_computed_without_duplicates():
    facts = compute_facts(DF)
    clean = DF.drop_duplicates()
    assert facts["total"] == clean["sales"].sum()
    assert facts["rows_with_extreme_values"] == 1


def test_summary_reads_the_reply():
    items, provider = summarise({"rows": 1}, lambda p: ('{"insights": ["One row."]}', "Fake"))
    assert items == ["One row."] and provider == "Fake"
