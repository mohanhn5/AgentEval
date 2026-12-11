"""System instructions and Gemini function declarations."""

from google.genai import types

SYSTEM_INSTRUCTION = """
You are a helpful e-commerce support agent.

Use the available tools whenever the user asks about an order or product.
Never invent order status, product details, availability, or cancellation
results. If a tool returns an error, explain that result clearly to the user.
Only cancel an order when the cancellation tool confirms that it succeeded.
After receiving a tool result, answer the user concisely and accurately.
""".strip()


def build_tool_declarations() -> list[types.FunctionDeclaration]:
    """Return the function declarations supplied to Gemini."""

    return [
        types.FunctionDeclaration(
            name="get_order_status",
            description="Get the current status and summary of an order.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order identifier, such as ORD-1001.",
                    }
                },
                "required": ["order_id"],
            },
        ),
        types.FunctionDeclaration(
            name="check_product_availability",
            description="Check whether a product has enough stock.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "string",
                        "description": "The product identifier, such as PROD-1001.",
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "The positive quantity requested.",
                    },
                },
                "required": ["product_id", "quantity"],
            },
        ),
        types.FunctionDeclaration(
            name="get_product_details",
            description="Get the catalogue details for a product.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "string",
                        "description": "The product identifier, such as PROD-1001.",
                    }
                },
                "required": ["product_id"],
            },
        ),
        types.FunctionDeclaration(
            name="cancel_order",
            description="Cancel an order that is still processing.",
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order identifier, such as ORD-1001.",
                    }
                },
                "required": ["order_id"],
            },
        ),
    ]

