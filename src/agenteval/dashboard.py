"""Streamlit dashboard for interactive AgentEval runs."""

from __future__ import annotations

import streamlit as st

from agenteval.agent.client import GeminiClient
from agenteval.agent.runner import GeminiAgent
from agenteval.config import get_settings
from agenteval.data.database import get_connection
from agenteval.data.seed import create_seeded_database
from agenteval.evaluation.cases import (
    DEFAULT_EVALUATION_CASES,
    EvaluationCase,
)
from agenteval.evaluation.metrics import EvaluationReport
from agenteval.evaluation.runner import run_evaluation_case


def _case_by_name(name: str) -> EvaluationCase:
    """Return the configured evaluation case with the selected name."""

    for case in DEFAULT_EVALUATION_CASES:
        if case.name == name:
            return case
    raise ValueError(f"Unknown evaluation case: {name}")


def _run_case(case: EvaluationCase) -> EvaluationReport:
    """Create the local agent dependencies and execute one evaluation case."""

    settings = get_settings()
    create_seeded_database(settings.database_path)
    connection = get_connection(settings.database_path)
    try:
        agent = GeminiAgent(connection, GeminiClient(settings))
        return run_evaluation_case(connection, agent, case)
    finally:
        connection.close()


def _show_report(report: EvaluationReport) -> None:
    """Render the evaluation report and trace details."""

    result = report.agent_result
    trace = result.trace
    st.subheader("Evaluation summary")
    summary_columns = st.columns(4)
    summary_columns[0].metric("Overall score", f"{report.overall_score:.0%}")
    summary_columns[1].metric("Status", "Passed" if report.passed else "Failed")
    summary_columns[2].metric("Tool calls", len(result.tool_calls))
    summary_columns[3].metric(
        "Latency",
        f"{trace.total_latency_ms:.0f} ms" if trace else "n/a",
    )

    st.subheader("Deterministic metrics")
    st.dataframe(
        [
            {
                "metric": score.name,
                "score": f"{score.score:.0%}",
                "passed": score.passed,
                "explanation": score.explanation,
            }
            for score in report.scores
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Agent response")
    st.write(result.final_answer or "No final answer was returned.")
    if result.error:
        st.error(result.error)

    st.subheader("Tool calls")
    if result.tool_calls:
        st.json(
            [
                {
                    "name": call.name,
                    "arguments": call.arguments,
                    "result": call.result,
                }
                for call in result.tool_calls
            ]
        )
    else:
        st.info("The agent did not call a tool.")

    st.subheader("Execution trace")
    if trace:
        st.caption(
            f"Run {trace.run_id} · model {trace.model} · "
            f"model calls {result.model_calls}"
        )
        st.json(trace.to_dict())


def main() -> None:
    """Render the AgentEval dashboard."""

    st.set_page_config(page_title="AgentEval", page_icon="🧪", layout="wide")
    st.title("AgentEval")
    st.caption("Evaluate a Gemini tool-calling e-commerce agent")

    settings = get_settings()
    with st.sidebar:
        st.header("Evaluation case")
        case_name = st.selectbox(
            "Choose a scenario",
            [case.name for case in DEFAULT_EVALUATION_CASES],
        )
        case = _case_by_name(case_name)
        st.write("**User request**")
        st.info(case.user_input)
        st.caption(f"Model: {settings.gemini_model}")
        st.caption(f"Database: {settings.database_path}")
        run_clicked = st.button(
            "Run evaluation",
            type="primary",
            use_container_width=True,
        )

    if not settings.gemini_api_key:
        st.warning("Add GEMINI_API_KEY to .env before running an evaluation.")

    if run_clicked:
        if not settings.gemini_api_key:
            st.error("Cannot run the agent without GEMINI_API_KEY.")
            return
        with st.spinner("Running the agent and evaluating the result..."):
            try:
                st.session_state["report"] = _run_case(case)
            except Exception as error:
                st.exception(error)

    report = st.session_state.get("report")
    if isinstance(report, EvaluationReport):
        _show_report(report)
    else:
        st.info("Choose an evaluation case and click 'Run evaluation'.")


if __name__ == "__main__":
    main()
