# app/agents/subgraphs/rag/graph.py
#
# Wires the RAG subgraph as an independent StateGraph.
# This function is called once at startup by the main graph builder in
# app/agents/graph.py, and the compiled result is registered as a node.
#
# Graph flow:
#
#   retrieve → validate → [conditional]
#                               ├── confidence OK  → synthesize → END
#                               ├── retry (reformulated query) → retrieve (loop)
#                               └── retries exhausted → END (synthesized_answer = "")

from langgraph.graph import StateGraph, END

from app.agents.subgraphs.rag.state import RAGState
from app.agents.subgraphs.rag.nodes import retrieve_node, validate_node, synthesize_node


def _route_after_validate(state: RAGState) -> str:
    # TODO: if state["synthesized_answer"] == "" and state["retry_count"] >= 2:
    #   return END  (retries exhausted, signal failure to main graph)

    # TODO: if state["confidence"] >= settings.rag_confidence_threshold:
    #   return "synthesize"

    # TODO: otherwise (reformulated query ready, retry_count was incremented):
    #   return "retrieve"  (loop back for another search)

    ...


def build_rag_subgraph():
    # TODO: create a StateGraph(RAGState)

    # TODO: add nodes: "retrieve", "validate", "synthesize"

    # TODO: set_entry_point("retrieve")

    # TODO: add_edge("retrieve", "validate")

    # TODO: add_conditional_edges("validate", _route_after_validate, {
    #     "synthesize": "synthesize",
    #     "retrieve": "retrieve",
    #     END: END,
    # })

    # TODO: add_edge("synthesize", END)

    # TODO: return graph.compile()

    ...
