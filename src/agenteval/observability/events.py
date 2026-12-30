"""Event types and records used by agent execution traces."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class EventType(StrEnum):
    """Lifecycle events emitted during one agent run."""

    RUN_STARTED = "run_started"
    MODEL_REQUEST_STARTED = "model_request_started"
    MODEL_RESPONSE_RECEIVED = "model_response_received"
    MODEL_REQUEST_FAILED = "model_request_failed"
    MODEL_RETRY_SCHEDULED = "model_retry_scheduled"
    TOOL_CALL_REQUESTED = "tool_call_requested"
    TOOL_EXECUTION_STARTED = "tool_execution_started"
    TOOL_EXECUTION_FINISHED = "tool_execution_finished"
    RUN_FINISHED = "run_finished"


@dataclass(frozen=True, slots=True)
class ExecutionEvent:
    """One timestamped event in an agent execution trace."""

    event_type: EventType
    timestamp: datetime
    elapsed_ms: float
    data: dict[str, Any] = field(default_factory=dict)

