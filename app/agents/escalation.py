"""Escalation node — notifies the business owner via Slack webhook.

Triggered when:
- The LLM-as-judge rejects a response after the maximum number of retries.
- A complaint subgraph classifies severity as "critical".
- The fallback subgraph marks the response as unsafe.
- The order subgraph cannot locate the order system.
"""

import logging

import httpx

from app.agents.state import AgentState
from app.config import settings

logger = logging.getLogger(__name__)


async def escalation_node(state: AgentState) -> AgentState:
    """Send an escalation notification to Slack and mark the conversation as escalated."""
    client_config = state.get("client_config", {})
    brand_name = client_config.get("brand_name", "Unknown client")

    # Use client-specific Slack webhook if configured, else fall back to the
    # global settings value (useful for the SaaS operator's own alerting).
    webhook_url = client_config.get("slack_webhook_url") or settings.slack_webhook_url

    message_blocks = _build_slack_payload(state, brand_name)

    if webhook_url:
        await _send_slack(webhook_url, message_blocks)
    else:
        logger.warning("No Slack webhook configured — escalation not sent for client %s", state.get("client_id"))

    # Set final_response to an empty string: the main graph will NOT send a
    # message to the customer when should_escalate is True (the platform handler
    # checks this flag before calling send_with_typing).
    return {**state, "final_response": "", "should_escalate": True}


def _build_slack_payload(state: AgentState, brand_name: str) -> dict:
    reason = _escalation_reason(state)
    return {
        "text": f":rotating_light: *Escalation required — {brand_name}*",
        "blocks": [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": f"🚨 Escalation — {brand_name}"},
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Reason:*\n{reason}"},
                    {"type": "mrkdwn", "text": f"*Platform:*\n{state.get('platform', 'unknown')}"},
                    {"type": "mrkdwn", "text": f"*User ID:*\n{state.get('user_id', '—')}"},
                    {"type": "mrkdwn", "text": f"*Intent:*\n{state.get('intent_category', '—')} / {state.get('intent_specific', '—')}"},
                ],
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Customer message:*\n```{state.get('message', '')}```",
                },
            },
        ],
    }


def _escalation_reason(state: AgentState) -> str:
    if state.get("retry_count", 0) >= settings.judge_max_retries:
        feedback = state.get("judge_feedback") or "no specific feedback"
        return f"Judge rejected response after {settings.judge_max_retries} retries. Feedback: {feedback}"
    if state.get("intent_category") == "COMPLAINT":
        return "Critical complaint detected"
    return "Response flagged as unsafe or unresolvable by agent"


async def _send_slack(webhook_url: str, payload: dict) -> None:
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(webhook_url, json=payload, timeout=10)
            if resp.status_code != 200:
                logger.error("Slack escalation failed (%s): %s", resp.status_code, resp.text)
    except Exception as exc:
        logger.error("Slack escalation exception: %s", exc)
