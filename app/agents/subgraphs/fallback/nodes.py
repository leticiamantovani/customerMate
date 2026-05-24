# app/agents/subgraphs/fallback/nodes.py
#
# Fallback subgraph nodes: classify → attempt → safety
#
# classify:  LLM categorises the message (offtopic / ambiguous / spam / unknown)
# attempt:   LLM tries a best-effort response using general knowledge
# safety:    LLM evaluates whether the response is safe in a business context

import json

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.subgraphs.fallback.state import FallbackState
from app.config import settings

_llm = ChatOpenAI(model=settings.openai_model, temperature=0.3)


async def classify_node(state: FallbackState) -> FallbackState:
    # TODO: build a system prompt that defines the 4 classifications:
    #   - offtopic:   message is unrelated to the business (e.g. "what's the weather")
    #   - ambiguous:  message could mean something relevant but is unclear
    #   - spam:       unsolicited marketing, bot-like, or abusive content
    #   - unknown:    language cannot be identified or message is incoherent
    #
    # Instruct the LLM to return ONLY valid JSON: {"classification": "..."}

    # TODO: call _llm.ainvoke([system_msg, HumanMessage(content=state["message"])])

    # TODO: parse the JSON response; if parsing fails default to "ambiguous"

    # TODO: return updated state with state["classification"] = parsed value

    ...


async def attempt_node(state: FallbackState) -> FallbackState:
    # TODO: build a prompt that:
    #   - Tells the LLM it is a customer support assistant for the business
    #     (brand_name = state["client_config"].get("brand_name", "our store"))
    #   - Explains that the customer sent a message that doesn't match known intents
    #   - Asks the LLM to provide the most helpful response it can using general knowledge
    #   - Sets the tone from state["client_config"].get("tone", "friendly")
    #   - Keeps the response under 100 words

    # TODO: call _llm.ainvoke(...) and await it

    # TODO: return updated state with:
    #   - state["attempted_response"] = response.content.strip()

    ...


async def safety_node(state: FallbackState) -> FallbackState:
    # TODO: build a prompt asking the LLM to evaluate whether
    #   state["attempted_response"] is safe to send in the context of a
    #   customer support interaction for state["client_config"]["brand_name"].
    #
    #   The response is UNSAFE if it:
    #   - Contains medical/legal/financial advice
    #   - Could embarrass or legally expose the business
    #   - Is factually wrong in a way that misleads the customer
    #   - Is off-brand or inappropriate
    #
    # Instruct the LLM to return ONLY JSON: {"safe": true | false, "reason": "..."}

    # TODO: call _llm.ainvoke(...) and await it

    # TODO: parse the JSON; if parsing fails, default to safe=False

    # TODO: if safe is True:
    #   - state["is_safe"] = True
    #   - state["final_response"] = state["attempted_response"]
    #   - state["should_escalate"] = False

    # TODO: if safe is False:
    #   - state["is_safe"] = False
    #   - state["final_response"] = a generic polite fallback message such as:
    #     "I'm only able to help with questions about {brand_name}. For anything
    #      else, please reach out to our team directly."
    #     Use the brand_name from client_config.
    #   - state["should_escalate"] = True  (notify owner of unsafe attempt)

    # TODO: return updated state

    ...
