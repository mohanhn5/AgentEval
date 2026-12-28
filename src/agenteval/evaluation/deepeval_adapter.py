"""Adapters between AgentEval results and DeepEval test cases.

DeepEval is an optional dependency. Imports happen inside public functions so
the deterministic evaluation layer remains usable without the extra.
"""

from collections.abc import Sequence
from typing import Any

from agenteval.agent.schemas import AgentRunResult
from agenteval.evaluation.cases import EvaluationCase


def _deepeval_types() -> tuple[Any, Any]:
    """Import DeepEval types and provide an actionable error when absent."""

    try:
        from deepeval.test_case import (
            LLMTestCase,
            ToolCall,
        )
    except ImportError as error:
        raise RuntimeError(
            "DeepEval is not installed. Run 'uv sync --extra evaluation'."
        ) from error
    return LLMTestCase, ToolCall


def build_deepeval_test_case(case: EvaluationCase, result: AgentRunResult) -> Any:
    """Convert one AgentEval case/result pair into a DeepEval test case."""

    LLMTestCase, ToolCall = _deepeval_types()
    actual_tools = [
        ToolCall(
            name=tool_call.name,
            input_parameters=tool_call.arguments,
            output=tool_call.result,
        )
        for tool_call in result.tool_calls
    ]
    expected_tools = [
        ToolCall(name=name, input_parameters=arguments)
        for name, arguments in zip(
            case.expected_tools,
            case.expected_arguments,
            strict=False,
        )
    ]
    completion_time = None
    if result.trace is not None and result.trace.total_latency_ms is not None:
        completion_time = result.trace.total_latency_ms / 1000

    return LLMTestCase(
        name=case.name,
        input=case.user_input,
        actual_output=result.final_answer,
        expected_output=" ".join(case.expected_final_facts),
        tools_called=actual_tools,
        expected_tools=expected_tools,
        completion_time=completion_time,
        additional_metadata={
            "agent_run_id": result.trace.run_id if result.trace else None,
            "agent_error": result.error,
            "token_usage": result.token_usage,
        },
    )


def build_deepeval_metrics(
    *,
    threshold: float = 0.5,
    should_consider_ordering: bool = True,
    should_exact_match: bool = True,
) -> list[Any]:
    """Build the built-in DeepEval metrics used in Phase 7."""

    try:
        from deepeval.metrics import (
            AnswerRelevancyMetric,
            ToolCorrectnessMetric,
        )
    except ImportError as error:
        raise RuntimeError(
            "DeepEval is not installed. Run 'uv sync --extra evaluation'."
        ) from error

    return [
        ToolCorrectnessMetric(
            threshold=threshold,
            should_consider_ordering=should_consider_ordering,
            should_exact_match=should_exact_match,
        ),
        AnswerRelevancyMetric(threshold=threshold),
    ]


def run_deepeval(
    test_cases: Sequence[Any],
    metrics: Sequence[Any] | None = None,
) -> Any:
    """Evaluate converted test cases with DeepEval's public API."""

    try:
        from deepeval import evaluate
    except ImportError as error:
        raise RuntimeError(
            "DeepEval is not installed. Run 'uv sync --extra evaluation'."
        ) from error

    selected_metrics = (
        list(metrics) if metrics is not None else build_deepeval_metrics()
    )
    return evaluate(test_cases=list(test_cases), metrics=selected_metrics)

