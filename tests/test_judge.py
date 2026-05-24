"""Tests for the judge node routing logic (once implemented).

These tests call route_after_judge directly — no LLM calls needed.
Write similar tests for judge_node itself using unittest.mock.patch on the LLM.
"""

import pytest

# Uncomment after implementing judge.py:
# from app.agents.judge import route_after_judge


def make_state(**overrides) -> dict:
    base = {
        "message": "Where is my order?",
        "user_id": "u1",
        "client_id": "c1",
        "platform": "whatsapp",
        "client_config": {"tone": "friendly"},
        "client_catalog_namespace": "client_test",
        "intent_category": "ORDER",
        "intent_specific": "order_status",
        "intent_confidence": 0.9,
        "conversation_history": [],
        "subgraph_response": "Your order is on the way!",
        "judge_approved": False,
        "judge_feedback": None,
        "retry_count": 0,
        "final_response": "",
        "should_escalate": False,
    }
    return {**base, **overrides}


@pytest.mark.skip(reason="Implement judge.py first")
def test_route_after_judge_approved():
    state = make_state(judge_approved=True, final_response="Your order is on the way!")
    # result = route_after_judge(state)
    # assert result == "send_response"
    pass


@pytest.mark.skip(reason="Implement judge.py first")
def test_route_after_judge_retry():
    state = make_state(judge_approved=False, retry_count=1, judge_feedback="Too vague")
    # result = route_after_judge(state)
    # assert result == "orchestrator"
    pass


@pytest.mark.skip(reason="Implement judge.py first")
def test_route_after_judge_escalate():
    state = make_state(should_escalate=True)
    # result = route_after_judge(state)
    # assert result == "escalation"
    pass
