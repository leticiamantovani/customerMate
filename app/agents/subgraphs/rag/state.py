# app/agents/subgraphs/rag/state.py
#
# The RAG subgraph handles PRODUCT intents: menu, prices, availability, ingredients.
#
# This state is INTERNAL to the RAG subgraph — it is not shared with AgentState.
# After the subgraph finishes, the caller (adapter node in graph.py) maps
# RAGState["synthesized_answer"] → AgentState["subgraph_response"].

from typing import TypedDict


class RAGState(TypedDict):
    # The search query to run against the vector store.
    # Initially set to the customer's message; may be reformulated by the
    # validate node if no relevant chunks are found (up to max 2 reformulations).
    query: str

    # The business client UUID — used to restrict pgvector search to this
    # client's namespace only. Never search across client namespaces.
    client_id: str

    # The pgvector namespace key for this client's catalog.
    # Passed directly to VectorStore.similarity_search(namespace=...).
    client_catalog_namespace: str

    # The top-k chunks returned by pgvector, already filtered by MMR reranking.
    # Each string is a raw text chunk from the catalog/FAQ documents.
    chunks: list[str]

    # The highest cosine similarity score among the returned chunks (0.0–1.0).
    # If below settings.rag_confidence_threshold (0.75), the validate node
    # triggers a query reformulation and retry.
    confidence: float

    # How many times the validate node has reformulated the query and retried.
    # Once retry_count >= 2 and confidence is still low, the subgraph returns
    # an empty synthesized_answer so the main graph routes to fallback instead.
    retry_count: int

    # The final synthesized answer produced by the synthesize node.
    # Empty string means no relevant chunks were found after all retries.
    synthesized_answer: str
