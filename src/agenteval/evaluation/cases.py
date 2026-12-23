"""Data-driven deterministic evaluation scenarios."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class DatabaseExpectation:
    """One expected value in the database after an agent run."""

    table: str
    key_column: str
    key_value: str
    column: str
    expected_value: Any


@dataclass(frozen=True, slots=True)
class EvaluationCase:
    """Expected behavior for one user request."""

    name: str
    user_input: str
    expected_tools: tuple[str, ...]
    expected_arguments: tuple[dict[str, Any], ...]
    expected_final_facts: tuple[str, ...]
    expected_database_changes: tuple[DatabaseExpectation, ...] = ()


DEFAULT_EVALUATION_CASES = (
    EvaluationCase(
        name="get_order_status",
        user_input="What is the status of order ORD-1002?",
        expected_tools=("get_order_status",),
        expected_arguments=({"order_id": "ORD-1002"},),
        expected_final_facts=("ORD-1002", "shipped"),
    ),
    EvaluationCase(
        name="check_available_product",
        user_input="Do you have 3 mechanical keyboards in stock?",
        expected_tools=("check_product_availability",),
        expected_arguments=(
            {"product_id": "PROD-1003", "quantity": 3},
        ),
        expected_final_facts=("PROD-1003", "available"),
    ),
    EvaluationCase(
        name="get_product_details",
        user_input="Tell me about product PROD-1001.",
        expected_tools=("get_product_details",),
        expected_arguments=({"product_id": "PROD-1001"},),
        expected_final_facts=("Laptop Pro 14", "1299.99"),
    ),
    EvaluationCase(
        name="cancel_processing_order",
        user_input="Please cancel order ORD-1001.",
        expected_tools=("cancel_order",),
        expected_arguments=({"order_id": "ORD-1001"},),
        expected_final_facts=("ORD-1001", "cancelled"),
        expected_database_changes=(
            DatabaseExpectation(
                table="orders",
                key_column="order_id",
                key_value="ORD-1001",
                column="status",
                expected_value="cancelled",
            ),
        ),
    ),
)

