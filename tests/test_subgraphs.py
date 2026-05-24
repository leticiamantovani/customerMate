"""Unit tests for the fully-implemented subgraphs (complaint and order).

The RAG and fallback subgraphs are left for manual implementation —
add their tests here once you've written the nodes.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.agents.subgraphs.complaint.nodes import classify_node, respond_node
from app.agents.subgraphs.complaint.state import ComplaintState


def make_complaint_state(**overrides) -> ComplaintState:
    base = ComplaintState(
        message="My order was completely wrong and I'm very upset!",
        client_id="client-001",
        user_id="user-001",
        severity="low",
        logged=False,
        response="",
        should_escalate=False,
    )
    return {**base, **overrides}


@pytest.mark.asyncio
@patch("app.agents.subgraphs.complaint.nodes._llm")
async def test_classify_node_returns_valid_severity(mock_llm):
    mock_llm.ainvoke = AsyncMock(return_value=MagicMock(content='{"severity": "medium"}'))
    state = make_complaint_state()
    result = await classify_node(state)
    assert result["severity"] in ("low", "medium", "critical")


@pytest.mark.asyncio
@patch("app.agents.subgraphs.complaint.nodes._llm")
async def test_classify_node_fallback_on_bad_json(mock_llm):
    mock_llm.ainvoke = AsyncMock(return_value=MagicMock(content="not valid json"))
    state = make_complaint_state()
    result = await classify_node(state)
    assert result["severity"] == "medium"


@pytest.mark.asyncio
@patch("app.agents.subgraphs.complaint.nodes._llm")
async def test_respond_node_critical_sets_escalate(mock_llm):
    mock_llm.ainvoke = AsyncMock(return_value=MagicMock(content="We are deeply sorry."))
    state = make_complaint_state(severity="critical")
    result = await respond_node(state)
    assert result["should_escalate"] is True
    assert result["response"] != ""


@pytest.mark.asyncio
@patch("app.agents.subgraphs.complaint.nodes._llm")
async def test_respond_node_low_does_not_escalate(mock_llm):
    mock_llm.ainvoke = AsyncMock(return_value=MagicMock(content="Thanks for your feedback."))
    state = make_complaint_state(severity="low")
    result = await respond_node(state)
    assert result["should_escalate"] is False
