import pandas as pd
import pytest

from datalens.pipeline.query import QueryError, ask, run_sql

DF = pd.DataFrame({"product": ["A", "B", "A"], "sales": [10, 20, 30]})


def test_select_works():
    result, truncated = run_sql(DF, "SELECT SUM(sales) AS total FROM data")
    assert result.iat[0, 0] == 60 and not truncated


@pytest.mark.parametrize("sql", [
    "DROP TABLE data",
    "DELETE FROM data",
    "SELECT 1; SELECT 2",
    "COPY data TO 'out.csv'",
    "SET enable_external_access = true",
    "SELECT * FROM read_csv('pyproject.toml')",
    "SELECT * FROM 'pyproject.toml'",
])
def test_unsafe_sql_is_rejected(sql):
    with pytest.raises(QueryError):
        run_sql(DF, sql)


def test_failed_query_is_retried_once():
    replies = iter([
        '{"sql": "SELECT nope FROM data", "explanation": "x"}',
        '{"sql": "SELECT COUNT(*) AS n FROM data", "explanation": "counts rows"}',
    ])
    answer = ask(DF, "how many?", lambda prompt: (next(replies), "Fake"))
    assert answer.retried and answer.result.iat[0, 0] == 3


def test_gives_up_after_one_retry():
    with pytest.raises(QueryError):
        ask(DF, "q", lambda prompt: ("not json", "Fake"))


def test_unanswerable_question():
    answer = ask(DF, "q", lambda prompt: ('{"sql": null, "explanation": "No."}', "Fake"))
    assert answer.result is None and answer.explanation == "No."
