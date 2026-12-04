"""Registry and dispatcher for the e-commerce tools."""

import sqlite3
from collections.abc import Callable, Mapping
from typing import Any

from agenteval.tools.common import ToolResult, error_result
from agenteval.tools.order_tools import cancel_order, get_order_status
from agenteval.tools.product_tools import (
    check_product_availability,
    get_product_details,
)

ToolFunction = Callable[..., ToolResult]

TOOL_REGISTRY: dict[str, ToolFunction] = {
    "get_order_status": get_order_status,
    "check_product_availability": check_product_availability,
    "get_product_details": get_product_details,
    "cancel_order": cancel_order,
}


def dispatch_tool(
    connection: sqlite3.Connection,
    tool_name: str,
    arguments: Mapping[str, Any],
) -> ToolResult:
    """Execute a registered tool using model-provided keyword arguments."""

    tool = TOOL_REGISTRY.get(tool_name)
    if tool is None:
        return error_result(
            "UNKNOWN_TOOL",
            f"Tool '{tool_name}' is not registered.",
        )

    try:
        return tool(connection, **dict(arguments))
    except TypeError as exc:
        return error_result("INVALID_ARGUMENT", str(exc))

