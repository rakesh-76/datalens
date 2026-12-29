"""The question box and answers."""
import os
import re

import streamlit as st

from datalens.llm.client import LLMError, generate
from datalens.pipeline.anomaly import METHOD, extreme_values, unusual_rows
from datalens.pipeline.charts import result_chart
from datalens.pipeline.insights import compute_facts, summarise
from datalens.pipeline.query import QueryError, ask, suggest_questions

MAX_QUESTIONS = 30  # per session, to protect the free quota


def _secret(name: str) -> str | None:
    if os.getenv(name):
        return os.getenv(name)
    try:
        return st.secrets.get(name)
    except FileNotFoundError:
        return None


ANOMALY_WORDS = re.compile(r"\b(unusual|anomal\w*|outliers?)\b", re.IGNORECASE)
INSIGHT_WORDS = re.compile(r"\b(insights?|key findings)\b", re.IGNORECASE)


def _answer(df, question: str) -> dict:
    if ANOMALY_WORDS.search(question):  # runs locally, no LLM call
        return {"extremes": extreme_values(df), "unusual": unusual_rows(df)}
    used = st.session_state.get("questions_used", 0)
    if used >= MAX_QUESTIONS:
        return {"error": "Question limit reached for this session."}
    st.session_state.questions_used = used + 1
    gemini, groq = _secret("GEMINI_API_KEY"), _secret("GROQ_API_KEY")
    if INSIGHT_WORDS.search(question):
        facts = compute_facts(df)
        try:
            with st.spinner("Writing insights..."):
                items, provider = summarise(facts, lambda p: generate(p, gemini, groq))
        except LLMError as error:
            return {"error": f"The AI service is unavailable ({error})"}
        except (ValueError, KeyError, TypeError):
            return {"error": "The AI reply couldn't be read. Please try again."}
        return {"insights": items, "facts": facts, "provider": provider}
    try:
        with st.spinner("Working out the answer..."):
            return {"answer": ask(df, question, lambda p: generate(p, gemini, groq))}
    except LLMError as error:
        return {"error": f"The AI service is unavailable ({error})"}
    except QueryError:
        return {"error": "I couldn't build a working query. Try rephrasing the question."}


def _show_anomalies(outcome: dict):
    for title, table in (("Extreme values", outcome["extremes"]),
                         ("Unusual combinations", outcome["unusual"])):
        st.markdown(f"**{title}**")
        if table.empty:
            st.write("None found.")
        else:
            st.dataframe(table.head(100), hide_index=True)
            if len(table) > 100:
                st.caption(f"Showing 100 of {len(table):,} rows.")
    st.caption("These are candidates to check, not proven errors.")
    with st.expander("View logic"):
        st.write(METHOD)


def _pick(suggestion: str):
    st.session_state.question = suggestion
    st.session_state.run_question = True


def render(df, data_id: str):
    st.subheader("Ask your data")
    st.caption("Column names and a few sample rows are sent to Gemini or Groq. "
               "Don't upload sensitive data.")
    if st.session_state.get("data_id") != data_id:  # new file or sheet
        st.session_state.data_id = data_id
        st.session_state.question = ""
        st.session_state.pop("outcome", None)

    with st.form("ask"):
        st.text_input("Your question", key="question", max_chars=300)
        submitted = st.form_submit_button("Ask", type="primary")

    for index, suggestion in enumerate(suggest_questions(df)):
        st.button(suggestion, key=f"suggestion_{index}", on_click=_pick, args=(suggestion,))

    question = st.session_state.question.strip()
    if (submitted or st.session_state.pop("run_question", False)) and question:
        st.session_state.outcome = _answer(df, question)

    outcome = st.session_state.get("outcome")
    if not outcome:
        return
    if "error" in outcome:
        st.error(outcome["error"])
        return
    if "extremes" in outcome:
        _show_anomalies(outcome)
        return
    if "insights" in outcome:
        for item in outcome["insights"]:
            st.markdown("- " + item.replace("$", "\\$"))
        with st.expander("View the computed facts"):
            st.json(outcome["facts"])
            st.caption(f"Written by {outcome['provider']}")
        return

    answer = outcome["answer"]
    result = answer.result
    if result is not None:
        if result.empty:
            st.info("No rows matched.")
        elif result.shape == (1, 1):
            value = result.iat[0, 0]
            shown = f"{value:,.2f}" if isinstance(value, float) else str(value)
            st.metric(result.columns[0], shown)
        else:
            st.dataframe(result, hide_index=True)
        if answer.truncated:
            st.caption(f"Showing the first {len(result):,} rows.")
    if result is not None and not result.empty:
        figure, message = result_chart(result, answer.chart)
        if figure:
            st.plotly_chart(figure, key="answer_chart")
        if message:
            st.info(message)
    st.write(answer.explanation)
    if answer.retried:
        st.caption("The first query failed; it was corrected automatically.")
    if answer.sql:
        with st.expander("View SQL"):
            st.code(answer.sql, language="sql")
            st.caption(f"Generated by {answer.provider}")
