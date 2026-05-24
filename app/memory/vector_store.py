# app/memory/vector_store.py
#
# pgvector-backed vector store — one namespace per client.
#
# Each business client's catalog documents are stored in the same PostgreSQL
# table but isolated by a metadata filter on `client_id`. This means:
# - No client can accidentally retrieve another client's data.
# - A single pgvector index covers all clients (efficient at scale).
#
# To index a new client catalog:
#   1. Split the raw text into chunks (512 tokens, 50 overlap) using
#      RecursiveCharacterTextSplitter.
#   2. Call index_documents(chunks, client_id, namespace).
#
# To query:
#   1. Call get_vector_store(namespace) → returns a LangChain VectorStore.
#   2. Call .similarity_search_with_score(query, k=top_k).

from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import PGVector

from app.config import settings

_embedder = OpenAIEmbeddings(model=settings.openai_embedding_model)


def get_vector_store(collection_name: str) -> PGVector:
    # TODO: return a PGVector instance configured with:
    #   - connection_string: settings.database_url
    #     NOTE: PGVector expects a synchronous psycopg2 connection string, not asyncpg.
    #     Replace "postgresql+asyncpg://" with "postgresql+psycopg2://" before passing.
    #   - embedding_function: _embedder
    #   - collection_name: collection_name  (this is the namespace key)
    #   - pre_delete_collection: False       (never drop existing data)
    #
    # Each unique collection_name is a separate namespace in the pgvector table.
    # Format: "client_{client_slug}"

    ...


async def index_documents(
    texts: list[str],
    client_id: str,
    collection_name: str,
    metadata: dict | None = None,
) -> None:
    # TODO: call get_vector_store(collection_name)

    # TODO: add_texts(texts, metadatas=[{"client_id": client_id, **(metadata or {})}] * len(texts))
    #   Adding client_id to every chunk's metadata enables filtering even if
    #   two collection_names ever overlap (belt-and-suspenders safety).
    #
    # NOTE: PGVector.add_texts is synchronous. Run it in a thread pool:
    #   import asyncio
    #   await asyncio.get_event_loop().run_in_executor(None, store.add_texts, texts, metadatas)

    ...


async def delete_client_documents(collection_name: str) -> None:
    # TODO: get the vector store for the collection_name and delete the collection.
    #   PGVector.delete_collection() drops all vectors in that namespace.
    #   Use this when offboarding a client or refreshing their catalog.
    ...
