# app/agents/intention.py
#
# Hierarchical intent classification — two levels:
#
#   Level 1 (LLM call):
#     Single prompt → one of 4 broad categories:
#     PRODUCT | ORDER | COMPLAINT | OFFTOPIC
#
#   Level 2 (embedding similarity):
#     Pre-computed example embeddings per category are compared against the
#     customer message embedding. The closest match determines intent_specific.
#     If the best cosine similarity < settings.intent_confidence_threshold (0.72),
#     the message goes to the fallback subgraph instead.
#
# Why two levels?
#   LLM calls are slower and more expensive. Level 1 narrows the space quickly
#   with a cheap short prompt; Level 2 uses embeddings (fast, cheap) to find
#   the specific intent within the category without another LLM round-trip.

import json
from typing import Any

import numpy as np
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.state import AgentState
from app.config import settings

_llm = ChatOpenAI(model=settings.openai_model, temperature=0)
_embedder = OpenAIEmbeddings(model=settings.openai_embedding_model)

# Pre-computed intent examples per category.
# Each key is a category; each value is a dict mapping intent_specific name
# to a list of example phrases that represent that intent.
# On first call, embed these phrases and cache the vectors.
#
# You should expand this dict with examples relevant to your domain.
INTENT_EXAMPLES: dict[str, dict[str, list[str]]] = {
    "PRODUCT": {
        "menu_request": ["what's on the menu", "show me your products", "what do you sell"],
        "price_inquiry": ["how much does X cost", "what is the price of", "is X expensive"],
        "availability": ["is X available", "do you have X in stock", "when will X be back"],
        "ingredients": ["what are the ingredients", "is X vegan", "does X contain gluten"],
    },
    "ORDER": {
        "order_status": ["where is my order", "order status", "track my package"],
        "order_cancel": ["cancel my order", "I want to cancel", "please cancel"],
        "change_address": ["change delivery address", "update my address", "wrong address"],
    },
    "COMPLAINT": {
        "product_complaint": ["the product was broken", "quality issue", "not as described"],
        "delivery_complaint": ["late delivery", "package never arrived", "wrong item sent"],
        "service_complaint": ["bad service", "rude staff", "terrible experience"],
    },
    "OFFTOPIC": {
        "general_chat": ["how are you", "what's the weather", "tell me a joke"],
        "spam": ["click here", "you won a prize", "free money"],
    },
}

# Module-level cache: populated on first call to avoid re-embedding every request.
# Shape: {"PRODUCT": {"menu_request": np.ndarray, ...}, ...}
_cached_example_embeddings: dict[str, dict[str, np.ndarray]] = {}


async def intention_node(state: AgentState) -> AgentState:
    # ── Level 1: broad category via LLM ──────────────────────────────────────

    # TODO: build a short system prompt listing the 4 categories and their
    #   descriptions, then ask the LLM to classify state["message"] into one.
    #   Instruct the LLM to return ONLY the category name — no explanation.

    # TODO: call _llm.ainvoke([system_msg, human_msg]) and await it.
    #   Parse the result to get one of: PRODUCT, ORDER, COMPLAINT, OFFTOPIC.
    #   If the LLM returns something unexpected, default to "OFFTOPIC".

    # ── Level 2: specific intent via embedding similarity ─────────────────────

    # TODO: call _ensure_embeddings_cached() to populate _cached_example_embeddings
    #   if this is the first request (lazy initialisation).

    # TODO: embed state["message"] using _embedder.aembed_query(state["message"])

    # TODO: iterate over INTENT_EXAMPLES[intent_category].items() and compute
    #   cosine similarity between the message embedding and each cached example vector.
    #   Track the best (highest) similarity score and the corresponding intent name.

    # TODO: if best_similarity >= settings.intent_confidence_threshold:
    #   - set state["intent_specific"] = best_intent_name
    #   - set state["intent_confidence"] = best_similarity
    # else:
    #   - set state["intent_category"] = "OFFTOPIC"  (route to fallback)
    #   - set state["intent_specific"] = "low_confidence"
    #   - set state["intent_confidence"] = best_similarity

    # TODO: return the updated state with intent_category, intent_specific,
    #   and intent_confidence filled in.

    ...


async def _ensure_embeddings_cached() -> None:
    # TODO: check if _cached_example_embeddings is already populated — if so, return early.

    # TODO: for each category and each (intent_name, phrases) in INTENT_EXAMPLES:
    #   - call _embedder.aembed_documents(phrases) to get a list of embeddings
    #   - average them with np.mean(..., axis=0) to get a single representative vector
    #   - store in _cached_example_embeddings[category][intent_name]

    ...


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    # TODO: compute and return cosine similarity between two numpy vectors.
    # Formula: dot(a, b) / (norm(a) * norm(b))
    # Edge case: if either norm is 0, return 0.0 to avoid division by zero.
    ...


def route_to_subgraph(state: AgentState) -> str:
    # TODO: inspect state["intent_category"] and return the target node name:
    #   "PRODUCT"   → "rag_agent"
    #   "ORDER"     → "order_agent"
    #   "COMPLAINT" → "complaint_agent"
    #   anything else (OFFTOPIC, low_confidence, etc.) → "fallback_agent"
    ...
