"""Explainable deterministic metrics for agent runs."""

import re
from dataclasses import dataclass
from typing import Any

from agenteval.agent.schemas import AgentRunResult
from agenteval.evaluation.cases import DatabaseExpectation, EvaluationCase

DatabaseSnapshot = dict[str, tuple[dict[str, Any], ...]]


@dataclass(frozen=True, slots=True)
class MetricScore:
    """One named metric score with an explanation."""

    name: str
    score: float
    passed: bool
    explanation: str


@dataclass(frozen=True, slots=True)
class EvaluationReport:
    """All deterministic metric results for one evaluation case."""

    case_name: str
    scores: tuple[MetricScore, ...]
    agent_result: AgentRunResult

    @property
    def overall_score(self) -> float:
        """Return the mean score across all metrics."""

        if not self.scores:
            return 0.0
        return sum(score.score for score in self.scores) / len(self.scores)

    @property
    def passed(self) -> bool:
        """Return whether every metric passed."""

        return all(score.passed for score in self.scores)


def tool_selection_correctness(
    expected: tuple[str, ...],
    result: AgentRunResult,
) -> MetricScore:
    """Score whether the agent selected the exact expected tool sequence."""

    actual = tuple(call.name for call in result.tool_calls)
    passed = actual == expected
    return MetricScore(
        name="tool_selection_correctness",
        score=1.0 if passed else 0.0,
        passed=passed,
        explanation=f"Expected tools {expected}; actual tools {actual}.",
    )


def tool_argument_accuracy(
    expected: tuple[dict[str, Any], ...],
    result: AgentRunResult,
) -> MetricScore:
    """Score exact positional equality of expected and actual tool arguments."""

    actual = tuple(call.arguments for call in result.tool_calls)
    if not expected and not actual:
        return MetricScore(
            name="tool_argument_accuracy",
            score=1.0,
            passed=True,
            explanation="No tool arguments were expected or provided.",
        )

    denominator = max(len(expected), len(actual))
    matches = sum(
        expected_arguments == actual_arguments
        for expected_arguments, actual_arguments in zip(
            expected,
            actual,
            strict=False,
        )
    )
    score = matches / denominator
    return MetricScore(
        name="tool_argument_accuracy",
        score=score,
        passed=score == 1.0,
        explanation=f"Expected arguments {expected}; actual arguments {actual}.",
    )


def final_answer_correctness(
    expected_facts: tuple[str, ...],
    result: AgentRunResult,
) -> MetricScore:
    """Score whether every required fact appears in the final answer."""

    answer = _normalize_fact(result.final_answer)
    missing = tuple(
        fact
        for fact in expected_facts
        if _normalize_fact(fact) not in answer
    )
    passed = not missing and result.error is None
    score = 1.0 if passed else (len(expected_facts) - len(missing)) / max(
        len(expected_facts), 1
    )
    return MetricScore(
        name="final_answer_correctness",
        score=score,
        passed=passed,
        explanation=(
            "All expected facts were found."
            if passed
            else f"Missing facts: {missing}; error: {result.error}."
        ),
    )


def _normalize_fact(value: str) -> str:
    """Normalize harmless display formatting before comparing answer facts."""

    return re.sub(r"[\s,$€£]", "", value.casefold())


def execution_trajectory(
    expected_tools: tuple[str, ...],
    result: AgentRunResult,
) -> MetricScore:
    """Score the complete expected path and absence of execution errors."""

    actual = tuple(call.name for call in result.tool_calls)
    passed = actual == expected_tools and result.error is None
    return MetricScore(
        name="execution_trajectory",
        score=1.0 if passed else 0.0,
        passed=passed,
        explanation=(
            "Expected trajectory completed."
            if passed
            else f"Trajectory tools={actual}, error={result.error}."
        ),
    )


def database_state_change(
    expectations: tuple[DatabaseExpectation, ...],
    after_snapshot: DatabaseSnapshot,
) -> MetricScore:
    """Score expected database values after the agent run."""

    if not expectations:
        return MetricScore(
            name="database_state_change",
            score=1.0,
            passed=True,
            explanation="No database change was expected.",
        )

    failures: list[str] = []
    for expectation in expectations:
        row = _find_row(after_snapshot, expectation)
        if row is None:
            failures.append(
                f"{expectation.table}.{expectation.key_value} was not found"
            )
        elif row.get(expectation.column) != expectation.expected_value:
            failures.append(
                f"{expectation.table}.{expectation.key_value}."
                f"{expectation.column} expected {expectation.expected_value!r}, "
                f"got {row.get(expectation.column)!r}"
            )

    score = (len(expectations) - len(failures)) / len(expectations)
    return MetricScore(
        name="database_state_change",
        score=score,
        passed=not failures,
        explanation=(
            "All expected database values matched."
            if not failures
            else "; ".join(failures)
        ),
    )


def task_completion(
    answer_score: MetricScore,
    database_score: MetricScore,
    trajectory_score: MetricScore,
) -> MetricScore:
    """Score whether the requested business task was completed end to end."""

    score = min(
        answer_score.score,
        database_score.score,
        trajectory_score.score,
    )
    passed = score == 1.0
    return MetricScore(
        name="task_completion",
        score=score,
        passed=passed,
        explanation=(
            "The task completed successfully."
            if passed
            else "The answer, trajectory, or database state did not fully match."
        ),
    )


def evaluate_case(
    case: EvaluationCase,
    result: AgentRunResult,
    after_snapshot: DatabaseSnapshot,
) -> EvaluationReport:
    """Evaluate one agent result against a deterministic case definition."""

    selection = tool_selection_correctness(case.expected_tools, result)
    arguments = tool_argument_accuracy(case.expected_arguments, result)
    answer = final_answer_correctness(case.expected_final_facts, result)
    trajectory = execution_trajectory(case.expected_tools, result)
    database = database_state_change(
        case.expected_database_changes,
        after_snapshot,
    )
    completion = task_completion(answer, database, trajectory)
    scores = (
        completion,
        selection,
        arguments,
        answer,
        trajectory,
        database,
    )
    return EvaluationReport(
        case_name=case.name,
        scores=scores,
        agent_result=result,
    )


def _find_row(
    snapshot: DatabaseSnapshot,
    expectation: DatabaseExpectation,
) -> dict[str, Any] | None:
    """Find a row using the key described by a database expectation."""

    for row in snapshot.get(expectation.table, ()):
        if row.get(expectation.key_column) == expectation.key_value:
            return row
    return None

