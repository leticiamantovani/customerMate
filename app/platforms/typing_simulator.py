"""Simulates natural typing behaviour for Instagram and WhatsApp.

Neither platform streams tokens. We fake a realistic feel by:
1. Activating the typing indicator before any processing.
2. Splitting long responses into paragraphs and sending them sequentially,
   with a proportional pause (and typing indicator) between chunks.
3. Waiting 0.03 s per character, capped at 4 s per chunk.
"""

import asyncio
import logging
from typing import Callable, Awaitable

from app.config import settings

logger = logging.getLogger(__name__)

# Type aliases for the platform send/typing callables
SendFn = Callable[[str, str], Awaitable[dict]]
TypingFn = Callable[[str], Awaitable[None]]


def _compute_delay(text: str) -> float:
    delay = len(text) * settings.typing_chars_per_second
    return min(delay, settings.typing_max_delay)


def _split_into_chunks(text: str) -> list[str]:
    """Split response by double-newline (paragraph breaks).

    Single newlines are kept inside chunks to preserve formatting.
    Empty strings after split are discarded.
    """
    chunks = [chunk.strip() for chunk in text.split("\n\n")]
    return [c for c in chunks if c]


async def send_with_typing(
    recipient_id: str,
    text: str,
    send_fn: SendFn,
    typing_on_fn: TypingFn,
    typing_off_fn: TypingFn | None = None,
) -> None:
    """Send a response with realistic typing simulation.

    Args:
        recipient_id:  Platform-specific recipient ID (PSID or phone number).
        text:          Full response text to send.
        send_fn:       Coroutine that sends a text message to the platform.
        typing_on_fn:  Coroutine that activates the typing indicator.
        typing_off_fn: Coroutine that deactivates the typing indicator (optional,
                       Instagram only — WhatsApp has no off action).
    """
    chunks = _split_into_chunks(text)

    if not chunks:
        logger.warning("send_with_typing received empty text for %s", recipient_id)
        return

    for chunk in chunks:
        # Activate typing indicator
        try:
            await typing_on_fn(recipient_id)
        except Exception as exc:
            logger.warning("typing_on failed for %s: %s", recipient_id, exc)

        # Wait proportionally to chunk length
        delay = _compute_delay(chunk)
        await asyncio.sleep(delay)

        # Deactivate typing indicator (Instagram only)
        if typing_off_fn:
            try:
                await typing_off_fn(recipient_id)
            except Exception as exc:
                logger.warning("typing_off failed for %s: %s", recipient_id, exc)

        # Send the chunk
        try:
            await send_fn(recipient_id, chunk)
        except Exception as exc:
            logger.error("send_fn failed for %s: %s", recipient_id, exc)
            raise

        # Brief pause between chunks so they don't arrive simultaneously
        if len(chunks) > 1:
            await asyncio.sleep(0.5)
