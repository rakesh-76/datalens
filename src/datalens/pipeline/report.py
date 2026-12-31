"""Build a downloadable HTML summary."""
import html

import pandas as pd


def build_report(name: str, rows: int, columns: int, report, figures: list, history: list) -> str:
    e = html.escape
    parts = [f"<h1>DataLens report: {e(name)}</h1><p>{rows:,} rows, {columns} columns</p>",
             "<h2>Data quality</h2><ul>", f"<li>{report.duplicate_rows} duplicate rows</li>"]
    parts += [f"<li>{e(c)}: {n} missing</li>" for c, n in report.missing.items()]
    parts += [f"<li>{e(c)}: {len(v)} mismatched values</li>" for c, v in report.mixed.items()]
    parts.append("</ul><h2>Charts</h2>")
    for index, figure in enumerate(figures):
        parts.append(figure.to_html(full_html=False, include_plotlyjs="cdn" if index == 0 else False))
    if history:
        parts.append("<h2>Questions and answers</h2>")
    for question, outcome in history:
        parts.append(f"<h3>{e(question)}</h3>")
        if "insights" in outcome:
            parts.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in outcome["insights"]) + "</ul>")
        elif "extremes" in outcome:
            parts.append(outcome["extremes"].head(100).to_html(index=False))
        elif "answer" in outcome:
            answer = outcome["answer"]
            if isinstance(answer.result, pd.DataFrame):
                parts.append(answer.result.head(100).to_html(index=False))
            parts.append(f"<p>{e(answer.explanation)}</p>")
        else:
            parts.append(f"<p>{e(outcome['error'])}</p>")
    style = "body{font-family:sans-serif;max-width:900px;margin:40px auto;padding:0 16px}td,th{padding:4px 10px}"
    return f"<!doctype html><meta charset='utf-8'><style>{style}</style>{''.join(parts)}"
