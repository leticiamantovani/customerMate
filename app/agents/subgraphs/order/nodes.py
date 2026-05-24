"""Order subgraph nodes.

Flow: extract_id → (interrupt if missing) → fetch → format
"""

import logging

import httpx
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import interrupt

from app.agents.subgraphs.order.state import OrderState
from app.config import settings

logger = logging.getLogger(__name__)

_llm = ChatOpenAI(model=settings.openai_model, temperature=0)


# ── extract_id ────────────────────────────────────────────────────────────────

async def extract_id_node(state: OrderState) -> OrderState:
    """Use the LLM to pull an order ID out of the customer's natural-language message.

    If no order ID is found, the node triggers a LangGraph interrupt so the graph
    pauses and the platform layer can ask the customer for it.
    The clarification question is generated dynamically by the LLM — never hardcoded.
    """
    system = SystemMessage(content=(
        "You are an assistant that extracts order IDs from customer messages. "
        "If you find an order ID, respond with ONLY the ID (e.g. '12345'). "
        "If there is no order ID, respond with the word NULL."
    ))
    human = HumanMessage(content=state["message"])

    response = await _llm.ainvoke([system, human])
    raw = response.content.strip()

    if raw.upper() == "NULL" or not raw:
        # Ask the LLM to craft a polite clarification question
        clarification_prompt = HumanMessage(content=(
            f"A customer said: '{state['message']}'\n"
            "They want order status but didn't provide their order number. "
            "Write a short, friendly question asking for their order number. "
            f"Use this brand tone: {state['client_config'].get('tone', 'friendly')}. "
            "Reply with ONLY the question."
        ))
        q_response = await _llm.ainvoke([clarification_prompt])
        clarification_question = q_response.content.strip()

        # LangGraph interrupt: pauses the graph and surfaces the question to the
        # caller (FastAPI webhook handler). The graph resumes when the customer replies.
        order_id = interrupt(clarification_question)
    else:
        order_id = raw

    return {**state, "order_id": order_id}


# ── fetch ─────────────────────────────────────────────────────────────────────

async def fetch_node(state: OrderState) -> OrderState:
    """Fetch order data from the configured order management system.

    The fetch strategy is determined by client_config["order_system"]:
      - "shopify"     → Shopify Admin REST API
      - "woocommerce" → WooCommerce REST API
      - "custom_api"  → generic GET to client_config["order_api_url"]
      - anything else → sets needs_escalation = True

    On network errors, also sets needs_escalation = True so the graph can
    route to the escalation node instead of sending a broken response.
    """
    config = state["client_config"]
    order_id = state["order_id"]
    order_data: dict | None = None

    try:
        match config.get("order_system"):
            case "shopify":
                order_data = await _fetch_shopify(order_id, config)
            case "woocommerce":
                order_data = await _fetch_woocommerce(order_id, config)
            case "custom_api":
                order_data = await _fetch_custom(order_id, config)
            case _:
                logger.warning("Unknown order_system '%s' — escalating", config.get("order_system"))
                return {**state, "order_data": None, "needs_escalation": True}
    except Exception as exc:
        logger.error("fetch_node error for order %s: %s", order_id, exc)
        return {**state, "order_data": None, "needs_escalation": True}

    if order_data is None:
        return {**state, "order_data": None, "needs_escalation": True}

    return {**state, "order_data": order_data, "needs_escalation": False}


async def _fetch_shopify(order_id: str, config: dict) -> dict | None:
    shop = config["shopify_shop"]
    token = config["shopify_token"]
    url = f"https://{shop}/admin/api/2024-01/orders/{order_id}.json"
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            url,
            headers={"X-Shopify-Access-Token": token},
            timeout=10,
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json().get("order")


async def _fetch_woocommerce(order_id: str, config: dict) -> dict | None:
    base_url = config["woo_url"]
    url = f"{base_url}/wp-json/wc/v3/orders/{order_id}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            url,
            auth=(config["woo_key"], config["woo_secret"]),
            timeout=10,
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


async def _fetch_custom(order_id: str, config: dict) -> dict | None:
    url = config["order_api_url"].rstrip("/") + f"/{order_id}"
    headers = {"Authorization": f"Bearer {config.get('order_api_token', '')}"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, headers=headers, timeout=10)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


# ── format ────────────────────────────────────────────────────────────────────

async def format_node(state: OrderState) -> OrderState:
    """Use the LLM to turn raw order data into a customer-friendly message.

    Passes the brand tone from client_config so the response matches the
    business's voice (e.g. formal for a luxury brand, casual for a food app).
    """
    order_data = state["order_data"]
    tone = state["client_config"].get("tone", "friendly and helpful")
    brand_name = state["client_config"].get("brand_name", "our store")

    system = SystemMessage(content=(
        f"You are the customer support assistant for {brand_name}. "
        f"Your tone is: {tone}. "
        "Format the following order information into a clear, concise message for the customer. "
        "Include: order status, estimated delivery (if available), and any relevant notes. "
        "Do not include raw JSON or technical field names."
    ))
    human = HumanMessage(content=f"Order data: {order_data}")

    response = await _llm.ainvoke([system, human])
    return {**state, "formatted_response": response.content.strip()}
