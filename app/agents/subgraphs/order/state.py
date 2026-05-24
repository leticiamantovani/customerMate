from typing import TypedDict


class OrderState(TypedDict):
    message: str
    client_config: dict
    order_id: str | None
    order_data: dict | None
    formatted_response: str
    needs_escalation: bool
