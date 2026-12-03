"""SQLite connection, schema initialization, and state snapshots."""

import sqlite3
from pathlib import Path
from typing import Any

TABLES = ("products", "orders", "order_items")
ORDER_BY = {
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_id, product_id",
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    price REAL NOT NULL CHECK (price >= 0),
    stock_quantity INTEGER NOT NULL CHECK (stock_quantity >= 0),
    category TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('processing', 'shipped', 'delivered', 'cancelled')
    ),
    total_amount REAL NOT NULL CHECK (total_amount >= 0),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL NOT NULL CHECK (unit_price >= 0),
    PRIMARY KEY (order_id, product_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product_id
    ON order_items(product_id);
"""


def get_connection(database_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection with row access and foreign keys enabled."""

    if str(database_path) != ":memory:":
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        database = str(path)
    else:
        database = ":memory:"

    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(connection: sqlite3.Connection) -> None:
    """Create the AgentEval schema if it does not already exist."""

    connection.executescript(SCHEMA_SQL)
    connection.commit()


def snapshot_database(
    connection: sqlite3.Connection,
) -> dict[str, tuple[dict[str, Any], ...]]:
    """Return a deterministic, JSON-like snapshot of all application tables."""

    snapshot: dict[str, tuple[dict[str, Any], ...]] = {}
    for table in TABLES:
        rows = connection.execute(
            f"SELECT * FROM {table} ORDER BY {ORDER_BY[table]}"
        ).fetchall()
        snapshot[table] = tuple(dict(row) for row in rows)
    return snapshot

