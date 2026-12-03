"""Deterministic synthetic data for local development and tests."""

import sqlite3
from pathlib import Path

from agenteval.config import get_settings
from agenteval.data.database import get_connection, initialize_database

PRODUCTS = (
    (
        "PROD-1001",
        "Laptop Pro 14",
        "A lightweight 14-inch laptop for professional work.",
        1299.99,
        7,
        "computers",
    ),
    (
        "PROD-1002",
        "Noise Cancelling Headphones",
        "Over-ear wireless headphones with active noise cancellation.",
        249.50,
        0,
        "audio",
    ),
    (
        "PROD-1003",
        "Mechanical Keyboard",
        "A compact mechanical keyboard with tactile switches.",
        89.95,
        24,
        "accessories",
    ),
)

ORDERS = (
    ("ORD-1001", "CUST-001", "processing", 1389.94, "2026-01-15T10:30:00+00:00"),
    ("ORD-1002", "CUST-002", "shipped", 249.50, "2026-01-16T14:45:00+00:00"),
    ("ORD-1003", "CUST-003", "delivered", 89.95, "2026-01-17T09:15:00+00:00"),
)

ORDER_ITEMS = (
    ("ORD-1001", "PROD-1001", 1, 1299.99),
    ("ORD-1001", "PROD-1003", 1, 89.95),
    ("ORD-1002", "PROD-1002", 1, 249.50),
    ("ORD-1003", "PROD-1003", 1, 89.95),
)


def seed_database(connection: sqlite3.Connection) -> None:
    """Insert the standard fixtures without duplicating existing records."""

    connection.executemany(
        """
        INSERT OR IGNORE INTO products
            (product_id, name, description, price, stock_quantity, category)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        PRODUCTS,
    )
    connection.executemany(
        """
        INSERT OR IGNORE INTO orders
            (order_id, customer_id, status, total_amount, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        ORDERS,
    )
    connection.executemany(
        """
        INSERT OR IGNORE INTO order_items
            (order_id, product_id, quantity, unit_price)
        VALUES (?, ?, ?, ?)
        """,
        ORDER_ITEMS,
    )
    connection.commit()


def create_seeded_database(database_path: str | Path) -> None:
    """Create and seed a database file for local development."""

    with get_connection(database_path) as connection:
        initialize_database(connection)
        seed_database(connection)


def main() -> None:
    """Create the configured local database when run as a module."""

    settings = get_settings()
    create_seeded_database(settings.database_path)
    print(f"Seeded database: {settings.database_path}")


if __name__ == "__main__":
    main()

