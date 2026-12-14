"""Structured execution traces for agent runs."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from agenteval.observability.events import EventType, ExecutionEvent
from agenteval.observability.timing import elapsed_ms, now_ns


@dataclass(slots=True)
class ExecutionTrace:
    """Collect lifecycle events and measurements for one agent execution."""

    user_input: str
    model: str
    run_id: str = field(default_factory=lambda: str(uuid4()))
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    ended_at: datetime | None = None
    total_latency_ms: float | None = None
    token_usage: dict[str, int] = field(default_factory=dict)
    events: list[ExecutionEvent] = field(default_factory=list)
    _started_ns: int = field(default_factory=now_ns, repr=False)

    def __post_init__(self) -> None:
        """Record the beginning of the run immediately after construction."""

        self.add_event(EventType.RUN_STARTED)

    def add_event(
        self,
        event_type: EventType,
        **data: Any,
    ) -> ExecutionEvent:
        """Append an event with its elapsed time from run start."""

        event = ExecutionEvent(
            event_type=event_type,
            timestamp=datetime.now(UTC),
            elapsed_ms=elapsed_ms(self._started_ns),
            data=data,
        )
        self.events.append(event)
        return event

    def finish(self, status: str, **data: Any) -> None:
        """Close the trace and record the final run status."""

        if self.ended_at is not None:
            return
        self.ended_at = datetime.now(UTC)
        self.total_latency_ms = elapsed_ms(self._started_ns)
        self.add_event(
            EventType.RUN_FINISHED,
            status=status,
            total_latency_ms=self.total_latency_ms,
            **data,
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly representation for dashboards and storage."""

        return {
            "run_id": self.run_id,
            "user_input": self.user_input,
            "model": self.model,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "total_latency_ms": self.total_latency_ms,
            "token_usage": dict(self.token_usage),
            "events": [
                {
                    "event_type": event.event_type.value,
                    "timestamp": event.timestamp.isoformat(),
                    "elapsed_ms": event.elapsed_ms,
                    "data": event.data,
                }
                for event in self.events
            ],
        }

