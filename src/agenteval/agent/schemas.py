"""Data structures returned by the Gemini agent runner."""

from dataclasses import dataclass, field
from typing import Any

from agenteval.observability.traces import ExecutionTrace
from agenteval.tools.common import ToolResult


@dataclass(frozen=True, slots=True)
class ToolCallRecord:
    """One model-requested tool call and the result returned to the model."""

    name: str
    arguments: dict[str, Any]
    result: ToolResult


@dataclass(slots=True)
class AgentRunResult:
    """The agent's final response plus basic execution metadata."""

    final_answer: str
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    model_calls: int = 0
    token_usage: dict[str, int] = field(default_factory=dict)
    error: str | None = None
    trace: ExecutionTrace | None = None

