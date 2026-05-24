from typing import Literal, TypedDict


class ComplaintState(TypedDict):
    message: str
    client_id: str
    user_id: str
    severity: Literal["low", "medium", "critical"]
    logged: bool
    response: str
    should_escalate: bool
