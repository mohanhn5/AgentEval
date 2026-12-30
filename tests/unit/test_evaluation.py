"""Tests for Phase 6 deterministic evaluation metrics."""

from agenteval.agent.schemas import AgentRunResult, ToolCallRecord
from agenteval.evaluation.cases import DatabaseExpectation, EvaluationCase
from agenteval.evaluation.metrics import evaluate_case, final_answer_correctness


def test_evaluate_successful_read_only_case() -> None:
    case = EvaluationCase(
        name="status_case",
        user_input="What is the status of ORD-1002?",
        expected_tools=("get_order_status",),
        expected_arguments=({"order_id": "ORD-1002"},),
        expected_final_facts=("ORD-1002", "shipped"),
    )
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

    report = evaluate_case(case, result, {"orders": (), "products": ()})

    assert report.passed is True
    assert report.overall_score == 1.0
    assert [score.name for score in report.scores] == [
        "task_completion",
        "tool_selection_correctness",
        "tool_argument_accuracy",
        "final_answer_correctness",
        "execution_trajectory",
        "database_state_change",
    ]


def test_evaluate_cancel_case_checks_database_state() -> None:
    case = EvaluationCase(
        name="cancel_case",
        user_input="Cancel ORD-1001.",
        expected_tools=("cancel_order",),
        expected_arguments=({"order_id": "ORD-1001"},),
        expected_final_facts=("ORD-1001", "cancelled"),
        expected_database_changes=(
            DatabaseExpectation(
                table="orders",
                key_column="order_id",
                key_value="ORD-1001",
                column="status",
                expected_value="cancelled",
            ),
        ),
    )
    result = AgentRunResult(
        final_answer="ORD-1001 was cancelled.",
        tool_calls=[
            ToolCallRecord(
                name="cancel_order",
                arguments={"order_id": "ORD-1001"},
                result={"success": True, "database_updated": True},
            )
        ],
    )
    snapshot = {
        "orders": ({"order_id": "ORD-1001", "status": "cancelled"},),
    }

    report = evaluate_case(case, result, snapshot)

    assert report.passed is True
    assert report.scores[0].name == "task_completion"


def test_evaluate_case_explains_wrong_tool_and_missing_fact() -> None:
    case = EvaluationCase(
        name="wrong_tool",
        user_input="What is the status of ORD-1002?",
        expected_tools=("get_order_status",),
        expected_arguments=({"order_id": "ORD-1002"},),
        expected_final_facts=("shipped",),
    )
    result = AgentRunResult(
        final_answer="I could not find that information.",
        tool_calls=[
            ToolCallRecord(
                name="get_product_details",
                arguments={"product_id": "PROD-1001"},
                result={"success": True},
            )
        ],
    )

    report = evaluate_case(case, result, {})

    assert report.passed is False
    assert report.scores[1].score == 0.0
    assert report.scores[2].score == 0.0
    assert "Missing facts" in report.scores[3].explanation


def test_final_answer_accepts_currency_formatting() -> None:
    result = AgentRunResult(
        final_answer=(
            "Laptop Pro 14 costs $1,299.99 and has 7 units available."
        )
    )

    score = final_answer_correctness(
        ("Laptop Pro 14", "1299.99", "available"),
        result,
    )

    assert score.passed is True
    assert score.score == 1.0

