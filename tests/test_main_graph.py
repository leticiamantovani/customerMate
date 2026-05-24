"""Smoke tests for the main graph routing.

These tests use mocked subgraphs to verify routing logic without real LLM calls.
Fill in the implementation once graph.py and intention.py are complete.
"""

import pytest

# from app.agents.intention import route_to_subgraph


def make_state(intent_category: str) -> dict:
    return {
        "message": "test",
        "user_id": "u1",
        "client_id": "c1",
        "platform": "instagram",
        "client_config": {},
        "client_catalog_namespace": "client_test",
        "intent_category": intent_category,
        "intent_specific": "",
        "intent_confidence": 0.9,
        "conversation_history": [],
        "subgraph_response": "",
        "judge_approved": False,
        "judge_feedback": None,
        "retry_count": 0,
        "final_response": "",
        "should_escalate": False,
    }


@pytest.mark.skip(reason="Implement intention.py first")
def test_route_product_to_rag():
    state = make_state("PRODUCT")
    # assert route_to_subgraph(state) == "rag_agent"
    pass


@pytest.mark.skip(reason="Implement intention.py first")
def test_route_order_to_order_agent():
    state = make_state("ORDER")
    # assert route_to_subgraph(state) == "order_agent"
    pass


@pytest.mark.skip(reason="Implement intention.py first")
def test_route_complaint_to_complaint_agent():
    state = make_state("COMPLAINT")
    # assert route_to_subgraph(state) == "complaint_agent"
    pass


@pytest.mark.skip(reason="Implement intention.py first")
def test_route_offtopic_to_fallback():
    state = make_state("OFFTOPIC")
    # assert route_to_subgraph(state) == "fallback_agent"
    pass
