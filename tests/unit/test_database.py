"""Tests for the Phase 2 SQLite database layer."""

import sqlite3

from agenteval.data.database import (
    get_connection,
    initialize_database,
    snapshot_database,
)
from agenteval.data.seed import seed_database


def create_seeded_connection() -> sqlite3.Connection:
    connection = get_connection(":memory:")
    initialize_database(connection)
    seed_database(connection)
    return connection


def test_schema_and_seed_data_are_created() -> None:
    connection = create_seeded_connection()

    assert connection.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 3
    assert connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 3
    assert connection.execute("SELECT COUNT(*) FROM order_items").fetchone()[0] == 4

    order = connection.execute(
        "SELECT status FROM orders WHERE order_id = ?", ("ORD-1001",)
    ).fetchone()
    assert order["status"] == "processing"

    connection.close()


def test_seed_data_is_idempotent() -> None:
    connection = create_seeded_connection()

    seed_database(connection)

    counts = connection.execute(
        "SELECT (SELECT COUNT(*) FROM products), "
        "(SELECT COUNT(*) FROM orders), "
        "(SELECT COUNT(*) FROM order_items)"
    ).fetchone()
    assert tuple(counts) == (3, 3, 4)

    connection.close()


def test_snapshot_captures_database_state_changes() -> None:
    connection = create_seeded_connection()

    before = snapshot_database(connection)
    connection.execute(
        "UPDATE orders SET status = ? WHERE order_id = ?",
        ("cancelled", "ORD-1001"),
    )
    connection.commit()
    after = snapshot_database(connection)

    assert before["orders"][0]["status"] == "processing"
    assert after["orders"][0]["status"] == "cancelled"
    assert before["products"] == after["products"]

    connection.close()


def test_foreign_keys_are_enabled() -> None:
    connection = create_seeded_connection()

    assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    connection.close()

