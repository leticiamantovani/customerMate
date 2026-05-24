from langgraph.graph import StateGraph, END

from app.agents.subgraphs.complaint.state import ComplaintState
from app.agents.subgraphs.complaint.nodes import classify_node, log_node, respond_node


def build_complaint_subgraph() -> StateGraph:
    graph = StateGraph(ComplaintState)

    graph.add_node("classify", classify_node)
    graph.add_node("log", log_node)
    graph.add_node("respond", respond_node)

    graph.set_entry_point("classify")
    graph.add_edge("classify", "log")
    graph.add_edge("log", "respond")
    graph.add_edge("respond", END)

    return graph.compile()
