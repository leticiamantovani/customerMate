# app/agents/subgraphs/fallback/state.py
#
# The fallback subgraph handles everything the other agents can't:
# off-topic messages, ambiguous queries, spam, unknown languages, and any
# message where the intention node's confidence was below the threshold.
#
# Flow: classify → [conditional]
#           ├── offtopic / ambiguous → attempt → safety → END
#           └── spam → END (no response sent, should_escalate stays False)

from typing import Literal, TypedDict


class FallbackState(TypedDict):
    # The raw customer message.
    message: str

    # Business client config — passed so the attempt and safety nodes can
    # reference the brand name and tone when crafting a polite response.
    client_config: dict

    # One of: "offtopic", "ambiguous", "spam", "unknown"
    # Set by the classify node. Determines which branch runs next.
    classification: Literal["offtopic", "ambiguous", "spam", "unknown"]

    # The response the attempt node generated — may be None if classification
    # was "spam" (the attempt node is skipped).
    attempted_response: str | None

    # Set by the safety node: True if the response is safe and relevant
    # to a business support context, False if it could harm or mislead.
    is_safe: bool

    # The text to return to AgentState["subgraph_response"]:
    # - If safe: the attempted_response
    # - If not safe: a polite default ("I can only help with X-related questions")
    # - If spam: empty string (caller checks this and sends nothing)
    final_response: str

    # Set to True when:
    # - safety node marks response as unsafe AND classification is not "spam"
    # This notifies the business owner that a message required a forced default.
    should_escalate: bool
