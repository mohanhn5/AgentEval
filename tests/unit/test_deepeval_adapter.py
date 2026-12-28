"""Tests for the optional DeepEval adapter without making judge API calls."""

import pytest

from agenteval.agent.schemas import AgentRunResult, ToolCallRecord
from agenteval.evaluation.cases import EvaluationCase
from agenteval.evaluation.deepeval_adapter import (
    build_deepeval_metrics,
    build_deepeval_test_case,
)

pytest.importorskip("deepeval")


def _case() -> EvaluationCase:
    return EvaluationCase(
        name="status_case",
        user_input="What is the status of ORD-1002?",
        expected_tools=("get_order_status",),
        expected_arguments=({"order_id": "ORD-1002"},),
        expected_final_facts=("ORD-1002", "shipped"),
    )


def test_build_deepeval_test_case_maps_tools_and_answer() -> None:
    result = AgentRunResult(
        final_answer="Order ORD-1002 is shipped.",
        tool_calls=[
            ToolCallRecord(
                name="get_order_status",
                arguments={"order_id": "ORD-1002"},
                result={"success": True, "status": "shipped"},
            )
        ],
    )

    test_case = build_deepeval_test_case(_case(), result)

    assert test_case.input == _case().user_input
    assert test_case.actual_output == result.final_answer
    assert test_case.tools_called[0].name == "get_order_status"
    assert test_case.tools_called[0].input_parameters == {"order_id": "ORD-1002"}
    assert test_case.expected_tools[0].name == "get_order_status"
    assert test_case.expected_tools[0].input_parameters == {"order_id": "ORD-1002"}


def test_build_deepeval_metrics_configures_tool_and_answer_metrics() -> None:
    metrics = build_deepeval_metrics(threshold=0.8)

    assert len(metrics) == 2
    assert {metric.__class__.__name__ for metric in metrics} == {
        "ToolCorrectnessMetric",
        "AnswerRelevancyMetric",
    }
    assert all(metric.threshold == 0.8 for metric in metrics)

