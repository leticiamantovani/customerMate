# app/agents/state.py
#
# Defines the shared state that flows through the ENTIRE main graph.
# Every node receives this TypedDict and returns a partial update — LangGraph
# merges the returned dict into the existing state automatically.
#
# Think of AgentState as the "memory" of one request as it travels through:
#   webhook → orchestrator → intention → subgraph → judge → send_response
#
# IMPORTANT: subgraph states (RAGState, OrderState, etc.) are SEPARATE TypedDicts.
# Each subgraph runs internally with its own state; the result is then written
# back into AgentState["subgraph_response"] before returning to the main graph.

from typing import Literal, TypedDict


class AgentState(TypedDict):
    # ── Input ─────────────────────────────────────────────────────────────────
    # The raw text message received from Instagram or WhatsApp.
    message: str

    # Platform-specific sender ID (Instagram PSID or WhatsApp phone number).
    user_id: str

    # UUID of the business client in the `clients` table — used to isolate
    # data (vector store namespace, config, escalation contacts, etc.).
    client_id: str

    # Which platform sent this message — affects which API client is used
    # when sending the response in the final node.
    platform: Literal["instagram", "whatsapp"]

    # ── Client context ────────────────────────────────────────────────────────
    # Loaded from the database before the graph starts. Contains:
    #   - tone: str                  (e.g. "casual and friendly")
    #   - brand_name: str
    #   - order_system: str          (e.g. "shopify", "woocommerce", "custom_api")
    #   - order_api_url: str | None
    #   - slack_webhook_url: str | None
    client_config: dict

    # The pgvector namespace key for this client's catalog embeddings.
    # Format: "client_{client_slug}" — never shared between clients.
    client_catalog_namespace: str

    # ── Classification ────────────────────────────────────────────────────────
    # Level 1: broad category determined by the intention node.
    # One of: "PRODUCT", "ORDER", "COMPLAINT", "OFFTOPIC"
    intent_category: str

    # Level 2: specific intent within the category (e.g. "menu_request",
    # "order_status", "delivery_complaint"). Set via embedding similarity.
    intent_specific: str

    # Cosine similarity score from the Level 2 embedding lookup (0.0–1.0).
    # If below settings.intent_confidence_threshold (0.72), route to fallback.
    intent_confidence: float

    # ── Conversation memory ───────────────────────────────────────────────────
    # Last N messages loaded from PostgreSQL before the graph runs.
    # Format: [{"role": "user" | "assistant", "content": "..."}]
    # Passed to subgraph LLM calls so they have conversational context.
    conversation_history: list[dict]

    # ── Subgraph result ───────────────────────────────────────────────────────
    # The response text returned by whichever subgraph handled the request.
    # Written by the adapter node that calls the subgraph, then read by the judge.
    subgraph_response: str

    # ── Judge ─────────────────────────────────────────────────────────────────
    # Set to True by the judge node when the response passes quality checks.
    judge_approved: bool

    # If the judge rejects the response, this contains the specific reason why.
    # Injected back into the orchestrator prompt on retry so the subgraph can
    # generate a better response.
    judge_feedback: str | None

    # How many times the judge has rejected and the graph has retried.
    # When retry_count >= settings.judge_max_retries (2), escalate instead.
    retry_count: int

    # ── Output ────────────────────────────────────────────────────────────────
    # The final text to send to the customer — set by the judge node on approval.
    final_response: str

    # When True, the send_response node skips sending and the escalation node
    # notifies the business owner instead.
    should_escalate: bool
