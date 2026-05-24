"""Orchestrator node — entry point of the main graph.

Responsibilities:
1. Load client config from the database (tone, brand_name, order_system, etc.)
2. Load recent conversation history from PostgreSQL
3. If judge_feedback is present (retry loop), inject it into a system prompt
   so the subgraph has context about what went wrong in the previous attempt.
4. Return the enriched state — the next node (intention) will classify the intent.

The orchestrator does NOT call an LLM directly on the first pass. It only calls
one when judge_feedback is present and it needs to reframe the message before
routing to the subgraph again.
"""

import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy import select

from app.agents.state import AgentState
from app.config import settings
from app.db.session import AsyncSessionLocal
from app.models.client import Client
from app.models.conversation import Conversation, Message

logger = logging.getLogger(__name__)

_llm = ChatOpenAI(model=settings.openai_model, temperature=0)

# How many previous messages to load as conversation context
HISTORY_LIMIT = 10


async def orchestrator_node(state: AgentState) -> AgentState:
    """Enrich state with client config and conversation history."""

    # ── Load client config ────────────────────────────────────────────────────
    async with AsyncSessionLocal() as db:
        client = await db.get(Client, state["client_id"])
        if not client:
            logger.error("Client not found: %s", state["client_id"])
            return {**state, "should_escalate": True}

        client_config = client.config or {}
        catalog_namespace = client.catalog_namespace

        # ── Load conversation history ─────────────────────────────────────────
        # Find the open conversation for this user+client combo
        result = await db.execute(
            select(Conversation)
            .where(
                Conversation.client_id == state["client_id"],
                Conversation.user_id == state["user_id"],
                Conversation.is_open.is_(True),
            )
            .order_by(Conversation.created_at.desc())
            .limit(1)
        )
        conversation = result.scalar_one_or_none()

        history: list[dict] = []
        if conversation:
            result = await db.execute(
                select(Message)
                .where(Message.conversation_id == conversation.id)
                .order_by(Message.created_at.desc())
                .limit(HISTORY_LIMIT)
            )
            messages = result.scalars().all()
            # Reverse so history is chronological (oldest first)
            history = [{"role": m.role, "content": m.content} for m in reversed(messages)]

    # ── Handle retry: inject judge feedback ───────────────────────────────────
    # When the judge rejected the previous response, judge_feedback explains why.
    # Prepend a note to the message so the subgraph LLM can correct the issue.
    message = state["message"]
    if state.get("judge_feedback"):
        message = (
            f"[RETRY — previous response was rejected for the following reason: "
            f"{state['judge_feedback']}]\n\n"
            f"Original message: {state['message']}"
        )
        logger.info("Orchestrator: retry with feedback — %s", state["judge_feedback"])

    return {
        **state,
        "message": message,
        "client_config": client_config,
        "client_catalog_namespace": catalog_namespace,
        "conversation_history": history,
        # Reset judge fields on retry so the subgraph starts fresh
        "judge_approved": False,
        "subgraph_response": "",
    }
