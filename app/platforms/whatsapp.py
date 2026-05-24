import hashlib
import hmac
import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

GRAPH_API_BASE = "https://graph.facebook.com/v19.0"


class WhatsAppClient:
    def __init__(
        self,
        phone_number_id: str | None = None,
        access_token: str | None = None,
    ):
        self.phone_number_id = phone_number_id or settings.whatsapp_phone_number_id
        self.token = access_token or settings.whatsapp_access_token

    # ── Signature verification ────────────────────────────────────────────────

    @staticmethod
    def verify_signature(payload: bytes, x_hub_signature: str) -> bool:
        """Validate that the request really came from Meta using HMAC-SHA256."""
        expected = hmac.new(
            settings.whatsapp_app_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        received = x_hub_signature.removeprefix("sha256=")
        return hmac.compare_digest(expected, received)

    # ── Typing indicator ──────────────────────────────────────────────────────

    async def set_typing(self, phone_number: str) -> None:
        """WhatsApp does not have a typing_off equivalent — just send typing_on."""
        url = f"{GRAPH_API_BASE}/{self.phone_number_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "recipient_type": "individual",
            "to": phone_number,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=10,
            )
            if resp.status_code != 200:
                logger.warning("WhatsApp typing failed: %s", resp.text)

    # ── Send message ──────────────────────────────────────────────────────────

    async def send_message(self, to: str, text: str) -> dict:
        url = f"{GRAPH_API_BASE}/{self.phone_number_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json()

    # ── Webhook parsing ───────────────────────────────────────────────────────

    @staticmethod
    def extract_message(body: dict) -> dict | None:
        """Pull the first text message out of a WhatsApp webhook payload.

        Returns a dict with keys: sender_id, text, message_id — or None if
        the event is not a standard text message (e.g. status update).
        """
        try:
            entry = body["entry"][0]
            changes = entry["changes"][0]
            value = changes["value"]

            # Status updates (delivered, read) arrive here too — skip them
            if "messages" not in value:
                return None

            msg = value["messages"][0]
            if msg.get("type") != "text":
                return None

            return {
                "sender_id": msg["from"],
                "text": msg["text"]["body"],
                "message_id": msg["id"],
            }
        except (KeyError, IndexError):
            return None


whatsapp_client = WhatsAppClient()
