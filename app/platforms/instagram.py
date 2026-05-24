import hashlib
import hmac
import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

GRAPH_API_BASE = "https://graph.facebook.com/v19.0"


class InstagramClient:
    def __init__(self, page_access_token: str | None = None):
        self.token = page_access_token or settings.instagram_page_access_token

    # ── Signature verification ────────────────────────────────────────────────

    @staticmethod
    def verify_signature(payload: bytes, x_hub_signature: str) -> bool:
        """Validate that the request really came from Meta using HMAC-SHA256."""
        expected = hmac.new(
            settings.instagram_app_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        received = x_hub_signature.removeprefix("sha256=")
        return hmac.compare_digest(expected, received)

    # ── Typing indicator ──────────────────────────────────────────────────────

    async def set_typing(self, recipient_id: str, *, on: bool) -> None:
        action = "typing_on" if on else "typing_off"
        await self._post_sender_action(recipient_id, action)

    async def _post_sender_action(self, recipient_id: str, action: str) -> None:
        url = f"{GRAPH_API_BASE}/me/messages"
        payload = {
            "recipient": {"id": recipient_id},
            "sender_action": action,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                url,
                json=payload,
                params={"access_token": self.token},
                timeout=10,
            )
            if resp.status_code != 200:
                logger.warning("Instagram sender_action failed: %s", resp.text)

    # ── Send message ──────────────────────────────────────────────────────────

    async def send_message(self, recipient_id: str, text: str) -> dict:
        url = f"{GRAPH_API_BASE}/me/messages"
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"text": text},
            "messaging_type": "RESPONSE",
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                url,
                json=payload,
                params={"access_token": self.token},
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json()

    # ── Webhook parsing ───────────────────────────────────────────────────────

    @staticmethod
    def extract_message(body: dict) -> dict | None:
        """Pull the first text message out of a webhook payload.

        Returns a dict with keys: sender_id, text, message_id — or None if
        the event is not a standard text message (e.g. delivery receipt).
        """
        try:
            entry = body["entry"][0]
            messaging = entry["messaging"][0]
            message = messaging.get("message", {})
            text = message.get("text")
            if not text:
                return None
            return {
                "sender_id": messaging["sender"]["id"],
                "text": text,
                "message_id": message.get("mid"),
            }
        except (KeyError, IndexError):
            return None


instagram_client = InstagramClient()
