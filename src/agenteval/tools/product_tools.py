"""Product catalogue tools backed by SQLite."""

import sqlite3

from agenteval.tools.common import (
    ToolResult,
    error_result,
    success_result,
    validate_identifier,
)


def check_product_availability(
    connection: sqlite3.Connection,
    product_id: str,
    quantity: int,
) -> ToolResult:
    """Check whether a product has enough stock for the requested quantity."""

    identifier_error = validate_identifier(product_id, "product_id")
    if identifier_error is not None:
        return identifier_error
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return error_result(
            "INVALID_ARGUMENT",
            "quantity must be a positive integer.",
        )

    product = connection.execute(
        """
        SELECT product_id, name, stock_quantity
        FROM products
        WHERE product_id = ?
        """,
        (product_id.strip(),),
    ).fetchone()
    if product is None:
        return error_result(
            "PRODUCT_NOT_FOUND",
            f"No product was found for product_id '{product_id}'.",
        )

    available = product["stock_quantity"] >= quantity
    return success_result(
        product_id=product["product_id"],
        product_name=product["name"],
        requested_quantity=quantity,
        stock_quantity=product["stock_quantity"],
        available=available,
    )


def get_product_details(
    connection: sqlite3.Connection,
    product_id: str,
) -> ToolResult:
    """Return catalogue details for one product."""

    identifier_error = validate_identifier(product_id, "product_id")
    if identifier_error is not None:
        return identifier_error

    product = connection.execute(
        """
        SELECT product_id, name, description, price, stock_quantity, category
        FROM products
        WHERE product_id = ?
        """,
        (product_id.strip(),),
    ).fetchone()
    if product is None:
        return error_result(
            "PRODUCT_NOT_FOUND",
            f"No product was found for product_id '{product_id}'.",
        )

    return success_result(
        product_id=product["product_id"],
        name=product["name"],
        description=product["description"],
        price=product["price"],
        stock_quantity=product["stock_quantity"],
        category=product["category"],
    )

