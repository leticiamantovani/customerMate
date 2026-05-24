"""Tests for webhook parsing and typing simulator."""

import asyncio
import pytest

from app.platforms.instagram import InstagramClient
from app.platforms.whatsapp import WhatsAppClient
from app.platforms.typing_simulator import send_with_typing, _compute_delay, _split_into_chunks


# ── Instagram webhook parsing ─────────────────────────────────────────────────

def test_instagram_extract_message_valid():
    payload = {
        "entry": [{
            "messaging": [{
                "sender": {"id": "123"},
                "message": {"text": "hello", "mid": "msg_001"},
            }]
        }]
    }
    result = InstagramClient.extract_message(payload)
    assert result == {"sender_id": "123", "text": "hello", "message_id": "msg_001"}


def test_instagram_extract_message_no_text():
    payload = {
        "entry": [{
            "messaging": [{
                "sender": {"id": "123"},
                "message": {"attachments": [{"type": "image"}]},
            }]
        }]
    }
    result = InstagramClient.extract_message(payload)
    assert result is None


def test_instagram_extract_message_empty():
    assert InstagramClient.extract_message({}) is None


# ── WhatsApp webhook parsing ──────────────────────────────────────────────────

def test_whatsapp_extract_message_valid():
    payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "from": "5511999999999",
                        "id": "wamid.abc",
                        "type": "text",
                        "text": {"body": "oi"},
                    }]
                }
            }]
        }]
    }
    result = WhatsAppClient.extract_message(payload)
    assert result == {"sender_id": "5511999999999", "text": "oi", "message_id": "wamid.abc"}


def test_whatsapp_extract_message_status_update():
    payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "statuses": [{"id": "wamid.abc", "status": "delivered"}]
                }
            }]
        }]
    }
    result = WhatsAppClient.extract_message(payload)
    assert result is None


# ── Typing simulator ──────────────────────────────────────────────────────────

def test_compute_delay_short_text():
    delay = _compute_delay("hi")
    assert delay == pytest.approx(0.06, abs=0.01)


def test_compute_delay_long_text():
    long_text = "x" * 1000
    delay = _compute_delay(long_text)
    assert delay == 4.0  # capped at max


def test_split_into_chunks_paragraphs():
    text = "Hello.\n\nHow can I help?\n\nGoodbye."
    chunks = _split_into_chunks(text)
    assert chunks == ["Hello.", "How can I help?", "Goodbye."]


def test_split_into_chunks_single():
    text = "No paragraph breaks here."
    assert _split_into_chunks(text) == ["No paragraph breaks here."]


def test_split_into_chunks_empty():
    assert _split_into_chunks("") == []


@pytest.mark.asyncio
async def test_send_with_typing_calls_all_fns():
    sent: list[str] = []
    typed_on = []
    typed_off = []

    async def mock_send(recipient_id, text):
        sent.append(text)

    async def mock_typing_on(recipient_id):
        typed_on.append(recipient_id)

    async def mock_typing_off(recipient_id):
        typed_off.append(recipient_id)

    await send_with_typing(
        recipient_id="user1",
        text="Hello.\n\nWorld.",
        send_fn=mock_send,
        typing_on_fn=mock_typing_on,
        typing_off_fn=mock_typing_off,
    )

    assert sent == ["Hello.", "World."]
    assert len(typed_on) == 2
    assert len(typed_off) == 2
