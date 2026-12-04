"""Order status and cancellation tools backed by SQLite."""

import sqlite3

from agenteval.tools.common import (
    ToolResult,
    error_result,
    success_result,
    validate_identifier,
)


def get_order_status(
    connection: sqlite3.Connection,
    order_id: str,
) -> ToolResult:
    """Return the current status and summary of an order."""

    identifier_error = validate_identifier(order_id, "order_id")
    if identifier_error is not None:
        return identifier_error

    order = connection.execute(
        """
        SELECT order_id, customer_id, status, total_amount, created_at
        FROM orders
        WHERE order_id = ?
        """,
        (order_id.strip(),),
    ).fetchone()
    if order is None:
        return error_result(
            "ORDER_NOT_FOUND",
            f"No order was found for order_id '{order_id}'.",
        )

    return success_result(
        order_id=order["order_id"],
        customer_id=order["customer_id"],
        status=order["status"],
        total_amount=order["total_amount"],
        created_at=order["created_at"],
    )


def cancel_order(
    connection: sqlite3.Connection,
    order_id: str,
) -> ToolResult:
    """Cancel an order only when it is still in the processing state."""

    identifier_error = validate_identifier(order_id, "order_id")
    if identifier_error is not None:
        return identifier_error

    normalized_order_id = order_id.strip()
    order = connection.execute(
        "SELECT order_id, status FROM orders WHERE order_id = ?",
        (normalized_order_id,),
    ).fetchone()
    if order is None:
        return error_result(
            "ORDER_NOT_FOUND",
            f"No order was found for order_id '{order_id}'.",
        )

    if order["status"] != "processing":
        return error_result(
            "ORDER_NOT_CANCELLABLE",
            f"Order '{normalized_order_id}' cannot be cancelled because its "
            f"status is '{order['status']}'.",
        )

    connection.execute(
        "UPDATE orders SET status = ? WHERE order_id = ?",
        ("cancelled", normalized_order_id),
    )
    connection.commit()

    return success_result(
        order_id=normalized_order_id,
        previous_status="processing",
        status="cancelled",
        database_updated=True,
    )

