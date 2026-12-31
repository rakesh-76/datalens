from datalens.pipeline.profile import Report
from datalens.pipeline.report import build_report


def test_report_escapes_user_text():
    page = build_report("<x>.csv", 1, 1, Report(), [], [("<script>", {"error": "no"})])
    assert "<script>" not in page and "&lt;script&gt;" in page
