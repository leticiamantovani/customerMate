# app/memory/store.py
#
# Conversation history store — persists and loads messages from PostgreSQL.
#
# Why not use LangChain's built-in memory?
# LangChain's memory objects are in-process and not shared across workers.
# We store history in PostgreSQL so any worker can pick up an interrupted
# conversation, and so conversations survive server restarts.

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.conversation import Conversation, Message


async def get_or_create_conversation(client_id: str, user_id: str, platform: str) -> Conversation:
    # TODO: open an AsyncSessionLocal context

    # TODO: query the Conversation table for an open conversation where:
    #   - client_id == client_id
    #   - user_id == user_id
    #   - is_open == True
    # Order by created_at DESC, limit 1.

    # TODO: if no open conversation exists, create a new Conversation:
    #   - Generate a new thread_id (use str(uuid.uuid4()))
    #   - Set platform, client_id, user_id, is_open=True
    #   - db.add(conversation) and await db.commit()
    #   - await db.refresh(conversation)

    # TODO: return the conversation object

    ...


async def save_message(
    conversation_id: str,
    role: str,
    content: str,
    intent_category: str | None = None,
    intent_specific: str | None = None,
    intent_confidence: float | None = None,
    handled_by: str | None = None,
    platform_message_id: str | None = None,
) -> Message:
    # TODO: open an AsyncSessionLocal context

    # TODO: create a new Message object with all provided fields

    # TODO: db.add(message), await db.commit(), await db.refresh(message)

    # TODO: return the saved message

    ...


async def load_history(conversation_id: str, limit: int = 10) -> list[dict]:
    # TODO: query Message table where conversation_id matches, ordered by created_at ASC.
    #   Limit to `limit` most recent messages (use DESC + slice, then reverse).

    # TODO: return a list of dicts in the format:
    #   [{"role": "user" | "assistant", "content": "..."}]
    #   This format is compatible with LangChain's message history format.

    ...


async def close_conversation(conversation_id: str) -> None:
    # TODO: set conversation.is_open = False and commit.
    # Call this when a human agent takes over or the session times out.
    ...
