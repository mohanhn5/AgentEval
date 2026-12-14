"""Tests for Phase 5 execution tracing and timing."""

from types import SimpleNamespace
from typing import Any

from google.genai import types

from agenteval.agent.runner import GeminiAgent
from agenteval.data.database import get_connection, initialize_database
from agenteval.data.seed import seed_database
from agenteval.observability.events import EventType


class FakeModelClient:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = responses

    def generate_content(self, **kwargs: Any) -> Any:
        return self.responses.pop(0)


def create_seeded_connection():
    connection = get_connection(":memory:")
    initialize_database(connection)
    seed_database(connection)
    return connection


def function_call_response(name: str, arguments: dict[str, Any]) -> Any:
    function_call = types.FunctionCall(name=name, args=arguments)
    content = types.Content(
        role="model",
        parts=[types.Part(function_call=function_call)],
    )
    return SimpleNamespace(
        function_calls=[function_call],
        candidates=[SimpleNamespace(content=content)],
        text=None,
        usage_metadata=SimpleNamespace(
            prompt_token_count=10,
            candidates_token_count=4,
            total_token_count=14,
        ),
    )


def final_response(text: str) -> Any:
    return SimpleNamespace(
        function_calls=None,
        candidates=[],
        text=text,
        usage_metadata=SimpleNamespace(
            prompt_token_count=12,
            candidates_token_count=8,
            total_token_count=20,
        ),
    )


def test_trace_records_model_tool_and_run_events() -> None:
    client = FakeModelClient(
        [
            function_call_response(
                "get_order_status", {"order_id": "ORD-1001"}
            ),
            final_response("Order ORD-1001 is processing."),
        ]
    )
    agent = GeminiAgent(create_seeded_connection(), client)

    result = agent.run("What is the status of ORD-1001?")

    assert result.trace is not None
    assert result.trace.ended_at is not None
    assert result.trace.total_latency_ms is not None
    assert result.trace.total_latency_ms >= 0
    assert result.trace.token_usage == {
        "prompt_token_count": 22,
        "candidates_token_count": 12,
        "total_token_count": 34,
    }
    assert [event.event_type for event in result.trace.events] == [
        EventType.RUN_STARTED,
        EventType.MODEL_REQUEST_STARTED,
        EventType.MODEL_RESPONSE_RECEIVED,
        EventType.TOOL_CALL_REQUESTED,
        EventType.TOOL_EXECUTION_STARTED,
        EventType.TOOL_EXECUTION_FINISHED,
        EventType.MODEL_REQUEST_STARTED,
        EventType.MODEL_RESPONSE_RECEIVED,
        EventType.RUN_FINISHED,
    ]


def test_trace_serializes_to_dashboard_friendly_data() -> None:
    client = FakeModelClient([final_response("Hello")])
    agent = GeminiAgent(create_seeded_connection(), client)

    trace = agent.run("Hello").trace

    assert trace is not None
    serialized = trace.to_dict()
    assert serialized["run_id"]
    assert serialized["model"] == "gemini-3.8-flash"
    assert serialized["ended_at"] is not None
    assert serialized["events"][-1]["event_type"] == "run_finished"

