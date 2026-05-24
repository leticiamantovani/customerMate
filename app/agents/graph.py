# app/agents/graph.py
#
# Builds and compiles the main StateGraph that wires:
#   orchestrator → intention → [subgraph] → judge → send_response / escalation
#
# Each subgraph is a compiled StateGraph registered as a regular node.
# LangGraph executes it like any other node — the subgraph's own entry/exit
# nodes are completely opaque to the main graph.
#
# IMPORTANT: This graph uses a MemorySaver checkpointer so that interrupted
# graphs (human-in-the-loop clarification) can be resumed by passing the same
# thread_id. The thread_id comes from the Conversation.thread_id column.

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.agents.state import AgentState
from app.agents.orchestrator import orchestrator_node
from app.agents.intention import intention_node, route_to_subgraph
from app.agents.judge import judge_node, route_after_judge
from app.agents.escalation import escalation_node

# Subgraph builders — each returns a compiled StateGraph
from app.agents.subgraphs.rag.graph import build_rag_subgraph
from app.agents.subgraphs.order.graph import build_order_subgraph
from app.agents.subgraphs.complaint.graph import build_complaint_subgraph
from app.agents.subgraphs.fallback.graph import build_fallback_subgraph


async def send_response_node(state: AgentState) -> AgentState:
    # TODO: this node is the final step before a response reaches the customer.
    #   It is reached only when judge_approved = True.
    #
    # Steps:
    # 1. Import the appropriate platform client based on state["platform"]:
    #    - "instagram" → from app.platforms.instagram import instagram_client
    #    - "whatsapp"  → from app.platforms.whatsapp import whatsapp_client
    #
    # 2. Call send_with_typing() from app.platforms.typing_simulator with:
    #    - recipient_id = state["user_id"]
    #    - text = state["final_response"]
    #    - send_fn = client.send_message
    #    - typing_on_fn = client.set_typing (with on=True for Instagram)
    #    - typing_off_fn = client.set_typing (with on=False, Instagram only)
    #
    # 3. Persist the assistant message to PostgreSQL:
    #    - Find the open Conversation for this user+client
    #    - Create a new Message(role="assistant", content=state["final_response"])
    #
    # 4. Return state unchanged (no fields need updating after sending)

    ...


def build_main_graph() -> StateGraph:
    # TODO: create a StateGraph(AgentState)

    # ── Register subgraphs as nodes ───────────────────────────────────────────
    # TODO: build each subgraph and add it as a node:
    #   graph.add_node("rag_agent",       build_rag_subgraph())
    #   graph.add_node("order_agent",     build_order_subgraph())
    #   graph.add_node("complaint_agent", build_complaint_subgraph())
    #   graph.add_node("fallback_agent",  build_fallback_subgraph())
    #
    # IMPORTANT: each subgraph receives a SUBset of AgentState.
    # You need adapter nodes (or __call__ wrappers) that:
    #   a) extract the fields the subgraph needs from AgentState
    #   b) call the compiled subgraph
    #   c) write the subgraph result back to AgentState["subgraph_response"]
    #
    # Example adapter for the RAG subgraph:
    #   async def rag_adapter(state: AgentState) -> AgentState:
    #       rag_input = RAGState(
    #           query=state["message"],
    #           client_id=state["client_id"],
    #           client_catalog_namespace=state["client_catalog_namespace"],
    #           chunks=[], confidence=0.0, retry_count=0, synthesized_answer="",
    #       )
    #       result = await rag_graph.ainvoke(rag_input)
    #       return {**state, "subgraph_response": result["synthesized_answer"]}
    #
    # Do the same for order, complaint, and fallback subgraphs.

    # TODO: add remaining nodes: orchestrator, intention, judge, escalation, send_response

    # ── Entry point ───────────────────────────────────────────────────────────
    # TODO: graph.set_entry_point("orchestrator")

    # ── Edges ─────────────────────────────────────────────────────────────────
    # TODO: orchestrator → intention (always)

    # TODO: intention → [conditional] using route_to_subgraph:
    #   "PRODUCT"   → "rag_agent"
    #   "ORDER"     → "order_agent"
    #   "COMPLAINT" → "complaint_agent"
    #   "*"         → "fallback_agent"

    # TODO: each subgraph adapter → "judge"

    # TODO: judge → [conditional] using route_after_judge:
    #   "send_response" → send_response_node → END
    #   "orchestrator"  → orchestrator_node  (retry loop)
    #   "escalation"    → escalation_node   → END

    # ── Compile with checkpointer ─────────────────────────────────────────────
    # TODO: checkpointer = MemorySaver()
    #   Return graph.compile(checkpointer=checkpointer)
    #
    # In production, replace MemorySaver with a PostgreSQL-backed checkpointer
    # (langgraph-checkpoint-postgres) so interrupted graphs survive server restarts.

    ...


# Module-level compiled graph instance — imported by main.py
# TODO: main_graph = build_main_graph()
