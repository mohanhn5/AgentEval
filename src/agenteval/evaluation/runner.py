"""Run deterministic evaluation cases around an existing agent instance."""

import sqlite3

from agenteval.agent.runner import GeminiAgent
from agenteval.data.database import snapshot_database
from agenteval.evaluation.cases import EvaluationCase
from agenteval.evaluation.metrics import (
    DatabaseSnapshot,
    EvaluationReport,
    evaluate_case,
)


def run_evaluation_case(
    connection: sqlite3.Connection,
    agent: GeminiAgent,
    case: EvaluationCase,
) -> EvaluationReport:
    """Run one case and compare the resulting database state."""

    agent_result = agent.run(case.user_input)
    after_snapshot: DatabaseSnapshot = snapshot_database(connection)
    return evaluate_case(case, agent_result, after_snapshot)

