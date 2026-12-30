"""Gemini tool-calling loop for the e-commerce agent."""

import sqlite3
from time import sleep
from typing import Any, Protocol

from google.genai import types

from agenteval.agent.prompts import SYSTEM_INSTRUCTION, build_tool_declarations
from agenteval.agent.schemas import AgentRunResult, ToolCallRecord
from agenteval.config import get_settings
from agenteval.observability.events import EventType
from agenteval.observability.timing import elapsed_ms, now_ns
from agenteval.observability.traces import ExecutionTrace
from agenteval.tools.common import error_result
from agenteval.tools.registry import dispatch_tool


class ModelClient(Protocol):
    """Protocol implemented by the real Gemini client and test fakes."""

    def generate_content(self, **kwargs: Any) -> Any:
        """Generate one model response."""


class GeminiAgent:
    """Run a bounded Gemini conversation with database-backed tools."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        model_client: ModelClient,
        model: str | None = None,
        max_steps: int = 8,
        max_retries: int | None = None,
        retry_base_delay: float | None = None,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1.")
        self.connection = connection
        self.model_client = model_client
        settings = get_settings()
        self.model = model or settings.gemini_model
        self.max_steps = max_steps
        self.max_retries = (
            settings.gemini_max_retries if max_retries is None else max_retries
        )
        self.retry_base_delay = (
            settings.gemini_retry_base_delay
            if retry_base_delay is None
            else retry_base_delay
        )
        if self.max_retries < 0:
            raise ValueError("max_retries cannot be negative.")
        if self.retry_base_delay <= 0:
            raise ValueError("retry_base_delay must be positive.")
        self._tool_config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[
                types.Tool(function_declarations=build_tool_declarations())
            ],
        )

    def run(self, user_input: str) -> AgentRunResult:
        """Run the agent until a final answer or the step limit is reached."""

        trace = ExecutionTrace(user_input=user_input, model=self.model)

        if not user_input.strip():
            trace.finish("invalid_input")
            return AgentRunResult(
                final_answer="",
                error="User input must be a non-empty string.",
                trace=trace,
            )

        contents: list[Any] = [user_input]
        tool_calls: list[ToolCallRecord] = []
        token_usage: dict[str, int] = {}

        model_call_number = 0
        for step in range(self.max_steps):
            response = None
            for attempt in range(self.max_retries + 1):
                model_call_number += 1
                trace.add_event(
                    EventType.MODEL_REQUEST_STARTED,
                    model_call=model_call_number,
                    step=step + 1,
                    attempt=attempt + 1,
                )
                model_started_ns = now_ns()
                try:
                    response = self.model_client.generate_content(
                        model=self.model,
                        contents=contents,
                        config=self._tool_config,
                    )
                    break
                except Exception as exc:
                    request_latency_ms = elapsed_ms(model_started_ns)
                    trace.add_event(
                        EventType.MODEL_REQUEST_FAILED,
                        model_call=model_call_number,
                        step=step + 1,
                        attempt=attempt + 1,
                        latency_ms=request_latency_ms,
                        error=str(exc),
                    )
                    if not self._should_retry(exc) or attempt >= self.max_retries:
                        trace.finish("model_error", error=str(exc))
                        return AgentRunResult(
                            final_answer="",
                            tool_calls=tool_calls,
                            model_calls=model_call_number,
                            token_usage=token_usage,
                            error=f"Model request failed: {exc}",
                            trace=trace,
                        )
                    delay = self.retry_base_delay * (2**attempt)
                    trace.add_event(
                        EventType.MODEL_RETRY_SCHEDULED,
                        model_call=model_call_number,
                        step=step + 1,
                        attempt=attempt + 1,
                        delay_seconds=delay,
                    )
                    sleep(delay)

            if response is None:
                raise RuntimeError("Model request loop ended without a response.")

            self._add_usage(token_usage, response)
            trace.token_usage = dict(token_usage)
            function_calls = getattr(response, "function_calls", None) or []
            request_latency_ms = elapsed_ms(model_started_ns)
            trace.add_event(
                EventType.MODEL_RESPONSE_RECEIVED,
                model_call=model_call_number,
                latency_ms=request_latency_ms,
                function_call_count=len(function_calls),
                token_usage=dict(token_usage),
            )
            if not function_calls:
                final_answer = getattr(response, "text", "") or ""
                trace.token_usage = dict(token_usage)
                trace.finish("completed", final_answer_length=len(final_answer))
                return AgentRunResult(
                    final_answer=final_answer,
                    tool_calls=tool_calls,
                    model_calls=model_call_number,
                    token_usage=token_usage,
                    trace=trace,
                )

            assistant_content = self._assistant_content(response)
            if assistant_content is not None:
                contents.append(assistant_content)

            tool_parts: list[types.Part] = []
            for function_call in function_calls:
                name = getattr(function_call, "name", None) or ""
                arguments = dict(getattr(function_call, "args", None) or {})
                trace.add_event(
                    EventType.TOOL_CALL_REQUESTED,
                    tool_name=name,
                    arguments=arguments,
                )
                trace.add_event(
                    EventType.TOOL_EXECUTION_STARTED,
                    tool_name=name,
                )
                tool_started_ns = now_ns()
                try:
                    result = dispatch_tool(self.connection, name, arguments)
                except Exception as exc:
                    result = error_result("TOOL_EXECUTION_ERROR", str(exc))
                trace.add_event(
                    EventType.TOOL_EXECUTION_FINISHED,
                    tool_name=name,
                    latency_ms=elapsed_ms(tool_started_ns),
                    success=result.get("success", False),
                    error_code=result.get("error_code"),
                )
                tool_calls.append(
                    ToolCallRecord(
                        name=name,
                        arguments=arguments,
                        result=result,
                    )
                )
                tool_parts.append(
                    types.Part.from_function_response(
                        name=name,
                        response=result,
                    )
                )

            # Gemini expects function responses in a user content turn.
            contents.append(types.Content(role="user", parts=tool_parts))

        return AgentRunResult(
            final_answer="",
            tool_calls=tool_calls,
            model_calls=self.max_steps,
            token_usage=token_usage,
            error=f"Maximum agent steps exceeded ({self.max_steps}).",
            trace=self._finish_max_steps_trace(trace),
        )

    @staticmethod
    def _finish_max_steps_trace(trace: ExecutionTrace) -> ExecutionTrace:
        trace.token_usage = dict(trace.token_usage)
        trace.finish("max_steps_exceeded")
        return trace

    @staticmethod
    def _should_retry(error: Exception) -> bool:
        """Return whether an error likely represents temporary unavailability."""

        message = str(error).casefold()
        retryable_markers = (
            "429",
            "500",
            "503",
            "resource_exhausted",
            "unavailable",
            "timeout",
            "timed out",
            "deadline exceeded",
        )
        return any(marker in message for marker in retryable_markers)

    @staticmethod
    def _assistant_content(response: Any) -> types.Content | None:
        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            return None
        return getattr(candidates[0], "content", None)

    @staticmethod
    def _add_usage(usage: dict[str, int], response: Any) -> None:
        metadata = getattr(response, "usage_metadata", None)
        if metadata is None:
            return
        fields = {
            "prompt_token_count": "prompt_token_count",
            "candidates_token_count": "candidates_token_count",
            "total_token_count": "total_token_count",
        }
        for output_key, attribute in fields.items():
            value = getattr(metadata, attribute, None)
            if isinstance(value, int):
                usage[output_key] = usage.get(output_key, 0) + value

