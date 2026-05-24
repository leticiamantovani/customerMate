from langgraph.graph import StateGraph, END

from app.agents.subgraphs.order.state import OrderState
from app.agents.subgraphs.order.nodes import extract_id_node, fetch_node, format_node


def _route_after_fetch(state: OrderState) -> str:
    if state.get("needs_escalation"):
        return END
    return "format"


def build_order_subgraph() -> StateGraph:
    graph = StateGraph(OrderState)

    graph.add_node("extract_id", extract_id_node)
    graph.add_node("fetch", fetch_node)
    graph.add_node("format", format_node)

    graph.set_entry_point("extract_id")
    graph.add_edge("extract_id", "fetch")
    graph.add_conditional_edges("fetch", _route_after_fetch, {"format": "format", END: END})
    graph.add_edge("format", END)

    return graph.compile()
