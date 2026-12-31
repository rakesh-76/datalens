import pandas as pd
import pytest

from datalens.pipeline.charts import result_chart
from datalens.pipeline.query import ask, run_sql

SALES = pd.DataFrame({"region": ["N", "S"], "total": [10, 20]})


@pytest.mark.parametrize("kind,trace", [("bar", "bar"), ("pie", "pie"), ("line", "scatter"),
                                        ("histogram", "histogram"), ("box", "box")])
def test_requested_charts(kind, trace):
    figure, message = result_chart(SALES, kind)
    assert figure.data[0].type == trace and message is None


def test_automatic_chart_depends_on_shape():
    assert result_chart(SALES)[0].data[0].type == "bar"
    assert result_chart(SALES.head(1)) == (None, None)


def test_unsuitable_request_gets_a_message():
    figure, message = result_chart(SALES, "scatter")
    assert figure is None and "scatter" in message


def test_pie_groups_small_slices():
    many = pd.DataFrame({"p": list("abcdefghijkl"), "v": range(1, 13)})
    assert len(result_chart(many, "pie")[0].data[0].labels) == 10


def test_dates_and_decimals_are_tidied():
    result, _ = run_sql(SALES, "SELECT DATE '2026-01-01' AS d, CAST(1.5 AS DECIMAL(4,1)) AS x")
    assert pd.api.types.is_datetime64_any_dtype(result["d"]) and result["x"].dtype == float


def test_histogram_keeps_more_than_the_table_limit():
    df = pd.DataFrame({"v": range(1500)})
    reply = '{"sql": "SELECT v FROM data", "explanation": "x", "chart": "histogram"}'
    answer = ask(df, "q", lambda prompt: (reply, "Fake"))
    assert answer.chart == "histogram" and len(answer.result) == 1500


def test_pie_shows_missing_labels_as_unknown():
    df = pd.DataFrame({"region": ["N", None], "total": [10, 5]})
    assert "Unknown" in result_chart(df, "pie")[0].data[0].labels
