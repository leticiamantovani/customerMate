"""Complaint subgraph nodes.

Flow: classify → log → respond
Critical complaints immediately set should_escalate = True.
"""

import json
import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy import select

from app.agents.subgraphs.complaint.state import ComplaintState
from app.config import settings
from app.db.session import AsyncSessionLocal
from app.models.complaint import Complaint

logger = logging.getLogger(__name__)

_llm = ChatOpenAI(model=settings.openai_model, temperature=0)


# ── classify ──────────────────────────────────────────────────────────────────

async def classify_node(state: ComplaintState) -> ComplaintState:
    """Classify complaint severity as low, medium, or critical.

    Returns a JSON verdict so we can parse it reliably without brittle
    string matching on free-form LLM output.
    """
    system = SystemMessage(content=(
        "You are a customer complaint severity classifier. "
        "Respond with ONLY valid JSON in this exact format: "
        '{"severity": "low" | "medium" | "critical"}\n\n'
        "Guidelines:\n"
        "- low: minor inconvenience, stylistic preference, general feedback\n"
        "- medium: product/service issue affecting the customer's experience\n"
        "- critical: safety issue, legal threat, public shaming intent, or very angry language"
    ))
    human = HumanMessage(content=state["message"])

    response = await _llm.ainvoke([system, human])

    try:
        verdict = json.loads(response.content)
        severity = verdict.get("severity", "medium")
    except (json.JSONDecodeError, AttributeError):
        logger.warning("classify_node: failed to parse JSON, defaulting to medium")
        severity = "medium"

    return {**state, "severity": severity}


# ── log ───────────────────────────────────────────────────────────────────────

async def log_node(state: ComplaintState) -> ComplaintState:
    """Persist the complaint to PostgreSQL with its severity for later review."""
    async with AsyncSessionLocal() as db:
        complaint = Complaint(
            client_id=state["client_id"],
            user_id=state["user_id"],
            severity=state["severity"],
            original_message=state["message"],
            escalated=state["severity"] == "critical",
        )
        db.add(complaint)
        await db.commit()

    return {**state, "logged": True}


# ── respond ───────────────────────────────────────────────────────────────────

async def respond_node(state: ComplaintState) -> ComplaintState:
    """Generate an empathetic response calibrated to the complaint severity.

    Critical complaints also set should_escalate = True so the main graph
    can notify the business owner after sending the response.
    """
    severity = state["severity"]

    tone_guidance = {
        "low": "calm, friendly, and reassuring",
        "medium": "empathetic, apologetic, and solution-focused",
        "critical": (
            "deeply apologetic, urgent, and professional. "
            "Acknowledge the seriousness and promise immediate follow-up from the team."
        ),
    }.get(severity, "empathetic and helpful")

    system = SystemMessage(content=(
        f"You are a customer support specialist. Tone: {tone_guidance}. "
        "Write a response to the customer's complaint. "
        "Do NOT invent specific solutions or compensations you cannot guarantee. "
        "Keep it under 150 words."
    ))
    human = HumanMessage(content=state["message"])

    response = await _llm.ainvoke([system, human])

    should_escalate = severity == "critical"

    return {**state, "response": response.content.strip(), "should_escalate": should_escalate}
