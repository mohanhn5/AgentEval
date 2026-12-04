"""Tests for the Phase 3 e-commerce tools."""

import sqlite3

from agenteval.data.database import get_connection, initialize_database
from agenteval.data.seed import seed_database
from agenteval.tools.order_tools import cancel_order, get_order_status
from agenteval.tools.product_tools import (
    check_product_availability,
    get_product_details,
)
from agenteval.tools.registry import dispatch_tool


def create_seeded_connection() -> sqlite3.Connection:
    connection = get_connection(":memory:")
    initialize_database(connection)
    seed_database(connection)
    return connection


def test_get_order_status_returns_existing_order() -> None:
    connection = create_seeded_connection()

    result = get_order_status(connection, "ORD-1001")

    assert result == {
        "success": True,
        "order_id": "ORD-1001",
        "customer_id": "CUST-001",
        "status": "processing",
        "total_amount": 1389.94,
        "created_at": "2026-01-15T10:30:00+00:00",
    }
    connection.close()


def test_get_order_status_handles_missing_order() -> None:
    connection = create_seeded_connection()

    result = get_order_status(connection, "ORD-9999")

    assert result["success"] is False
    assert result["error_code"] == "ORDER_NOT_FOUND"
    connection.close()


def test_check_product_availability_reports_stock() -> None:
    connection = create_seeded_connection()

    available = check_product_availability(connection, "PROD-1003", 3)
    unavailable = check_product_availability(connection, "PROD-1002", 1)

    assert available["available"] is True
    assert available["stock_quantity"] == 24
    assert unavailable["available"] is False
    assert unavailable["stock_quantity"] == 0
    connection.close()


def test_check_product_availability_validates_quantity() -> None:
    connection = create_seeded_connection()

    result = check_product_availability(connection, "PROD-1001", 0)

    assert result["success"] is False
    assert result["error_code"] == "INVALID_ARGUMENT"
    connection.close()


def test_get_product_details_returns_catalogue_data() -> None:
    connection = create_seeded_connection()

    result = get_product_details(connection, "PROD-1001")

    assert result["success"] is True
    assert result["name"] == "Laptop Pro 14"
    assert result["category"] == "computers"
    assert result["price"] == 1299.99
    connection.close()


def test_cancel_order_updates_processing_order() -> None:
    connection = create_seeded_connection()

    result = cancel_order(connection, "ORD-1001")
    status = connection.execute(
        "SELECT status FROM orders WHERE order_id = ?", ("ORD-1001",)
    ).fetchone()["status"]

    assert result["success"] is True
    assert result["status"] == "cancelled"
    assert result["database_updated"] is True
    assert status == "cancelled"
    connection.close()


def test_cancel_order_rejects_shipped_order_without_changing_it() -> None:
    connection = create_seeded_connection()

    result = cancel_order(connection, "ORD-1002")
    status = connection.execute(
        "SELECT status FROM orders WHERE order_id = ?", ("ORD-1002",)
    ).fetchone()["status"]

    assert result["success"] is False
    assert result["error_code"] == "ORDER_NOT_CANCELLABLE"
    assert status == "shipped"
    connection.close()


def test_dispatch_tool_routes_registered_tool() -> None:
    connection = create_seeded_connection()

    result = dispatch_tool(
        connection,
        "get_product_details",
        {"product_id": "PROD-1003"},
    )

    assert result["success"] is True
    assert result["product_id"] == "PROD-1003"
    connection.close()


def test_dispatch_tool_rejects_unknown_tool() -> None:
    connection = create_seeded_connection()

    result = dispatch_tool(connection, "delete_account", {})

    assert result == {
        "success": False,
        "error_code": "UNKNOWN_TOOL",
        "message": "Tool 'delete_account' is not registered.",
    }
    connection.close()

