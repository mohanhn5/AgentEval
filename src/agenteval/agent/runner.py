"""Gemini tool-calling loop for the e-commerce agent."""

import sqlite3
from typing import Any, Protocol

from google.genai import types

from agenteval.agent.prompts import SYSTEM_INSTRUCTION, build_tool_declarations
from agenteval.agent.schemas import AgentRunResult, ToolCallRecord
from agenteval.config import get_settings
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
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1.")
        self.connection = connection
        self.model_client = model_client
        self.model = model or get_settings().gemini_model
        self.max_steps = max_steps
        self._tool_config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[
                types.Tool(function_declarations=build_tool_declarations())
            ],
        )

    def run(self, user_input: str) -> AgentRunResult:
        """Run the agent until a final answer or the step limit is reached."""

        if not user_input.strip():
            return AgentRunResult(
                final_answer="",
                error="User input must be a non-empty string.",
            )

        contents: list[Any] = [user_input]
        tool_calls: list[ToolCallRecord] = []
        token_usage: dict[str, int] = {}

        for step in range(self.max_steps):
            try:
                response = self.model_client.generate_content(
                    model=self.model,
                    contents=contents,
                    config=self._tool_config,
                )
            except Exception as exc:
                return AgentRunResult(
                    final_answer="",
                    tool_calls=tool_calls,
                    model_calls=step + 1,
                    token_usage=token_usage,
                    error=f"Model request failed: {exc}",
                )

            self._add_usage(token_usage, response)
            function_calls = getattr(response, "function_calls", None) or []
            if not function_calls:
                return AgentRunResult(
                    final_answer=getattr(response, "text", "") or "",
                    tool_calls=tool_calls,
                    model_calls=step + 1,
                    token_usage=token_usage,
                )

            assistant_content = self._assistant_content(response)
            if assistant_content is not None:
                contents.append(assistant_content)

            tool_parts: list[types.Part] = []
            for function_call in function_calls:
                name = getattr(function_call, "name", None) or ""
                arguments = dict(getattr(function_call, "args", None) or {})
                result = dispatch_tool(self.connection, name, arguments)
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

            contents.append(types.Content(role="tool", parts=tool_parts))

        return AgentRunResult(
            final_answer="",
            tool_calls=tool_calls,
            model_calls=self.max_steps,
            token_usage=token_usage,
            error=f"Maximum agent steps exceeded ({self.max_steps}).",
        )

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

