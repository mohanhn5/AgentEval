"""Domain models used by the AgentEval database layer."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Product:
    """A product available in the synthetic catalogue."""

    product_id: str
    name: str
    description: str
    price: Decimal
    stock_quantity: int
    category: str


@dataclass(frozen=True, slots=True)
class Order:
    """A customer order and its current lifecycle status."""

    order_id: str
    customer_id: str
    status: str
    total_amount: Decimal
    created_at: datetime


@dataclass(frozen=True, slots=True)
class OrderItem:
    """A product line belonging to an order."""

    order_id: str
    product_id: str
    quantity: int
    unit_price: Decimal

