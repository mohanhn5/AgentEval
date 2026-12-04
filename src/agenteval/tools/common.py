"""Shared result and input-validation helpers for e-commerce tools."""

from typing import Any

ToolResult = dict[str, Any]


def success_result(**values: Any) -> ToolResult:
    """Build a successful, JSON-friendly tool response."""

    return {"success": True, **values}


def error_result(error_code: str, message: str) -> ToolResult:
    """Build a structured tool error that can be returned to an agent."""

    return {
        "success": False,
        "error_code": error_code,
        "message": message,
    }


def validate_identifier(value: str, field_name: str) -> ToolResult | None:
    """Return an error for an empty identifier, otherwise return ``None``."""

    if not isinstance(value, str) or not value.strip():
        return error_result(
            "INVALID_ARGUMENT",
            f"{field_name} must be a non-empty string.",
        )
    return None

