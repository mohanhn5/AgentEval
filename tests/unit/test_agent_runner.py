"""Mocked tests for the Phase 4 Gemini agent loop."""

from types import SimpleNamespace
from typing import Any

from google.genai import types

from agenteval.agent.prompts import build_tool_declarations
from agenteval.agent.runner import GeminiAgent
from agenteval.data.database import get_connection, initialize_database
from agenteval.data.seed import seed_database


class FakeModelClient:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = responses
        self.requests: list[dict[str, Any]] = []

    def generate_content(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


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
    )


def final_response(text: str) -> Any:
    return SimpleNamespace(function_calls=None, candidates=[], text=text)


def test_tool_declarations_include_all_four_tools() -> None:
    declarations = build_tool_declarations()

    assert [declaration.name for declaration in declarations] == [
        "get_order_status",
        "check_product_availability",
        "get_product_details",
        "cancel_order",
    ]


def test_agent_executes_tool_then_returns_final_answer() -> None:
    client = FakeModelClient(
        [
            function_call_response(
                "get_order_status", {"order_id": "ORD-1001"}
            ),
            final_response("Your order ORD-1001 is processing."),
        ]
    )
    agent = GeminiAgent(create_seeded_connection(), client)

    result = agent.run("What is the status of order ORD-1001?")

    assert result.error is None
    assert result.final_answer == "Your order ORD-1001 is processing."
    assert result.model_calls == 2
    assert len(result.tool_calls) == 1
    assert result.tool_calls[0].name == "get_order_status"
    assert result.tool_calls[0].result["status"] == "processing"
    assert len(client.requests) == 2
    tool_response_content = client.requests[1]["contents"][-1]
    assert tool_response_content.role == "user"
    assert tool_response_content.parts[0].function_response.name == (
        "get_order_status"
    )


def test_agent_applies_cancel_tool_and_preserves_database_result() -> None:
    connection = create_seeded_connection()
    client = FakeModelClient(
        [
            function_call_response("cancel_order", {"order_id": "ORD-1001"}),
            final_response("Order ORD-1001 was cancelled."),
        ]
    )
    agent = GeminiAgent(connection, client)

    result = agent.run("Please cancel order ORD-1001.")

    status = connection.execute(
        "SELECT status FROM orders WHERE order_id = ?", ("ORD-1001",)
    ).fetchone()["status"]
    assert result.error is None
    assert result.tool_calls[0].result["database_updated"] is True
    assert status == "cancelled"
    connection.close()


def test_agent_stops_after_maximum_steps() -> None:
    client = FakeModelClient(
        [function_call_response("get_order_status", {"order_id": "ORD-1001"})]
        * 2
    )
    agent = GeminiAgent(create_seeded_connection(), client, max_steps=2)

    result = agent.run("Keep checking this order.")

    assert result.final_answer == ""
    assert result.error == "Maximum agent steps exceeded (2)."
    assert result.model_calls == 2


def test_agent_rejects_empty_user_input_without_calling_model() -> None:
    client = FakeModelClient([])
    agent = GeminiAgent(create_seeded_connection(), client)

    result = agent.run("   ")

    assert result.error == "User input must be a non-empty string."
    assert client.requests == []


def test_agent_retries_temporary_model_error(monkeypatch) -> None:
    client = FakeModelClient(
        [RuntimeError("503 UNAVAILABLE"), final_response("Recovered.")]
    )
    monkeypatch.setattr("agenteval.agent.runner.sleep", lambda _: None)
    agent = GeminiAgent(
        create_seeded_connection(),
        client,
        max_retries=1,
        retry_base_delay=0.01,
    )

    result = agent.run("What is the status of order ORD-1002?")

    assert result.error is None
    assert result.final_answer == "Recovered."
    assert result.model_calls == 2
    assert result.trace is not None
    assert any(
        event.event_type.value == "model_retry_scheduled"
        for event in result.trace.events
    )


def test_agent_does_not_retry_permanent_model_error(monkeypatch) -> None:
    client = FakeModelClient([RuntimeError("404 NOT_FOUND")])
    monkeypatch.setattr("agenteval.agent.runner.sleep", lambda _: None)
    agent = GeminiAgent(create_seeded_connection(), client, max_retries=2)

    result = agent.run("What is the status of order ORD-1002?")

    assert result.error is not None
    assert "404 NOT_FOUND" in result.error
    assert result.model_calls == 1
    assert len(client.requests) == 1

