# app/agents/subgraphs/fallback/graph.py
#
# Wires the fallback subgraph as an independent StateGraph.
#
# Flow:
#   classify → [conditional]
#       ├── "spam"    → END  (no response — graph.py checks final_response == "")
#       └── any other → attempt → safety → END

from langgraph.graph import StateGraph, END

from app.agents.subgraphs.fallback.state import FallbackState
from app.agents.subgraphs.fallback.nodes import classify_node, attempt_node, safety_node


def _route_after_classify(state: FallbackState) -> str:
    # TODO: if state["classification"] == "spam" → return END
    # TODO: otherwise → return "attempt"
    ...


def build_fallback_subgraph():
    # TODO: create StateGraph(FallbackState)

    # TODO: add nodes: "classify", "attempt", "safety"

    # TODO: set_entry_point("classify")

    # TODO: add_conditional_edges("classify", _route_after_classify, {
    #     "attempt": "attempt",
    #     END: END,
    # })

    # TODO: add_edge("attempt", "safety")

    # TODO: add_edge("safety", END)

    # TODO: return graph.compile()

    ...
