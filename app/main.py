"""FastAPI application — webhook entry points for Instagram and WhatsApp.

Each platform sends webhooks to:
  GET  /webhook/{platform}  — verification challenge (Meta requirement)
  POST /webhook/{platform}  — incoming message events

Message flow:
  1. Verify HMAC-SHA256 signature to confirm the request is from Meta.
  2. Parse the payload to extract sender ID, text, and message ID.
  3. Deduplicate using platform_message_id (Meta sometimes sends duplicates).
  4. Persist the incoming user message to PostgreSQL.
  5. Invoke the main LangGraph with the appropriate thread_id.
  6. If the graph is interrupted (human-in-the-loop clarification):
     - Send the clarification question to the customer.
     - Store the graph thread_id so the next message resumes the same graph.
  7. Otherwise: the graph's send_response_node handles delivery.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, Query, Header, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.session import get_db, engine, Base
from app.models import client, conversation, complaint  # noqa: F401 — register models
from app.platforms.instagram import instagram_client, InstagramClient
from app.platforms.whatsapp import whatsapp_client, WhatsAppClient
from app.platforms.typing_simulator import send_with_typing
from app.memory.store import get_or_create_conversation, save_message

logger = logging.getLogger(__name__)

# Deferred import: main_graph is built inside build_main_graph() which requires
# the database to be up. Import it after the lifespan startup.
_main_graph = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create all tables on startup (idempotent — does not drop existing data)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Build the compiled main graph (registers subgraphs, allocates checkpointer)
    global _main_graph
    # TODO: uncomment once graph.py is implemented:
    # from app.agents.graph import build_main_graph
    # _main_graph = build_main_graph()
    logger.info("CustomerMate started — webhooks ready")

    yield

    await engine.dispose()


app = FastAPI(
    title="CustomerMate",
    description="Multi-agent customer support for Instagram and WhatsApp",
    version="0.1.0",
    lifespan=lifespan,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _get_client_by_platform_id(platform: str, platform_id: str):
    """Look up the business Client record for the given platform sender ID.

    In production, each Client row stores the Instagram page ID or WhatsApp
    phone number ID so we can identify which business owns the conversation.
    For now this is a stub — replace with a real DB lookup.
    """
    # TODO: query Client table where instagram_page_id or whatsapp_phone_number_id
    # matches platform_id. Return the first active client.
    # For local testing, you can hardcode a test client_id here.
    return None


async def _invoke_graph(
    client_id: str,
    user_id: str,
    platform: str,
    message: str,
    thread_id: str,
) -> dict:
    """Invoke the main LangGraph and return its final state."""
    if _main_graph is None:
        logger.error("Main graph not initialized")
        raise RuntimeError("Graph not initialized")

    config = {"configurable": {"thread_id": thread_id}}
    state = await _main_graph.ainvoke(
        {
            "message": message,
            "user_id": user_id,
            "client_id": client_id,
            "platform": platform,
            "judge_approved": False,
            "should_escalate": False,
            "retry_count": 0,
            "judge_feedback": None,
            "subgraph_response": "",
            "final_response": "",
            "conversation_history": [],
            "intent_category": "",
            "intent_specific": "",
            "intent_confidence": 0.0,
            "client_config": {},
            "client_catalog_namespace": "",
        },
        config=config,
    )
    return state


# ── Instagram webhooks ────────────────────────────────────────────────────────

@app.get("/webhook/instagram")
async def instagram_verify(
    hub_mode: str = Query(alias="hub.mode"),
    hub_challenge: str = Query(alias="hub.challenge"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
):
    """Meta webhook verification — returns the challenge if the token matches."""
    if hub_mode == "subscribe" and hub_verify_token == settings.instagram_verify_token:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook/instagram")
async def instagram_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
):
    body_bytes = await request.body()

    if x_hub_signature_256 and not InstagramClient.verify_signature(body_bytes, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid signature")

    body = await request.json()
    msg = InstagramClient.extract_message(body)

    if not msg:
        return {"status": "ignored"}

    sender_id: str = msg["sender_id"]
    text: str = msg["text"]
    message_id: str | None = msg.get("message_id")

    # In a real deployment, look up the client by the Instagram page ID
    # received in body["entry"][0]["id"].
    page_id = body.get("entry", [{}])[0].get("id", "")
    client_record = await _get_client_by_platform_id("instagram", page_id)

    if not client_record:
        logger.warning("No client found for Instagram page_id=%s", page_id)
        return {"status": "no_client"}

    # Persist user message and get/create conversation
    convo = await get_or_create_conversation(client_record.id, sender_id, "instagram")
    await save_message(
        conversation_id=convo.id,
        role="user",
        content=text,
        platform_message_id=message_id,
    )

    # Activate typing indicator immediately so the user sees a response is coming
    await instagram_client.set_typing(sender_id, on=True)

    try:
        await _invoke_graph(
            client_id=client_record.id,
            user_id=sender_id,
            platform="instagram",
            message=text,
            thread_id=convo.thread_id,
        )
    finally:
        await instagram_client.set_typing(sender_id, on=False)

    return {"status": "ok"}


# ── WhatsApp webhooks ─────────────────────────────────────────────────────────

@app.get("/webhook/whatsapp")
async def whatsapp_verify(
    hub_mode: str = Query(alias="hub.mode"),
    hub_challenge: str = Query(alias="hub.challenge"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook/whatsapp")
async def whatsapp_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
):
    body_bytes = await request.body()

    if x_hub_signature_256 and not WhatsAppClient.verify_signature(body_bytes, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid signature")

    body = await request.json()
    msg = WhatsAppClient.extract_message(body)

    if not msg:
        return {"status": "ignored"}

    sender_id: str = msg["sender_id"]
    text: str = msg["text"]
    message_id: str | None = msg.get("message_id")

    phone_number_id = (
        body.get("entry", [{}])[0]
        .get("changes", [{}])[0]
        .get("value", {})
        .get("metadata", {})
        .get("phone_number_id", "")
    )
    client_record = await _get_client_by_platform_id("whatsapp", phone_number_id)

    if not client_record:
        logger.warning("No client found for WhatsApp phone_number_id=%s", phone_number_id)
        return {"status": "no_client"}

    convo = await get_or_create_conversation(client_record.id, sender_id, "whatsapp")
    await save_message(
        conversation_id=convo.id,
        role="user",
        content=text,
        platform_message_id=message_id,
    )

    await whatsapp_client.set_typing(sender_id)

    await _invoke_graph(
        client_id=client_record.id,
        user_id=sender_id,
        platform="whatsapp",
        message=text,
        thread_id=convo.thread_id,
    )

    return {"status": "ok"}


# ── Health check ──────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "env": settings.app_env}
