# CustomerMate

Multi-agent customer support system for Instagram and WhatsApp, built with LangGraph and FastAPI.

## Architecture

```mermaid
flowchart TD
    WH[Webhook\nFastAPI POST] --> ORC[orchestrator_node\nloads client config + history]
    ORC --> INT[intention_node\nhierarchical intent classification]

    INT -->|PRODUCT| RAG[rag_agent\nRAG subgraph]
    INT -->|ORDER| ORD[order_agent\nOrder subgraph]
    INT -->|COMPLAINT| CMP[complaint_agent\nComplaint subgraph]
    INT -->|OFFTOPIC / low confidence| FB[fallback_agent\nFallback subgraph]

    RAG --> JDG[judge_node\nLLM-as-judge]
    ORD --> JDG
    CMP --> JDG
    FB  --> JDG

    JDG -->|approved| SR[send_response_node\ntyping indicator + chunked send]
    JDG -->|rejected, retry < 2| ORC
    JDG -->|rejected, retry ≥ 2| ESC[escalation_node\nSlack notification]

    SR --> END([END])
    ESC --> END
```

### Multi-agent subgraph pattern

Each agent is an **independent** `StateGraph` with its own state schema, LLM calls, and internal retry logic. The main graph treats each compiled subgraph as an opaque node — it only sees the result written to `AgentState["subgraph_response"]`.

```
main graph state (AgentState)
    │
    ├── orchestrator_node
    ├── intention_node
    │
    ├── rag_agent ─────── [RAGState]
    │       retrieve → validate → synthesize
    │
    ├── order_agent ────── [OrderState]
    │       extract_id → (interrupt?) → fetch → format
    │
    ├── complaint_agent ── [ComplaintState]
    │       classify → log → respond
    │
    └── fallback_agent ─── [FallbackState]
            classify → (attempt → safety)?
```

### Self-correcting agent pattern (LLM-as-judge)

```
subgraph response
    ↓
judge_node (evaluates: completeness, tone match, hallucinations, length)
    ↓ approved             → send_response_node
    ↓ rejected (retry < 2) → orchestrator (with feedback injected into state)
    ↓ rejected (retry ≥ 2) → escalation_node
```

### Human-in-the-loop (clarification)

When a subgraph needs information from the customer (e.g. order ID), LangGraph's `interrupt()` pauses the graph mid-execution. The webhook handler sends the dynamically-generated clarification question and stores the `thread_id`. The next message from the customer resumes the same graph from the interrupt point.

## Project structure

```
app/
├── agents/
│   ├── graph.py          ← main StateGraph (TODO: implement)
│   ├── state.py          ← AgentState TypedDict (TODO: implement)
│   ├── orchestrator.py   ← loads client config + conversation history ✓
│   ├── intention.py      ← hierarchical intent classification (TODO)
│   ├── judge.py          ← LLM-as-judge with retry loop (TODO)
│   ├── escalation.py     ← Slack notification ✓
│   └── subgraphs/
│       ├── rag/          ← retrieve, validate, synthesize (TODO)
│       ├── order/        ← extract_id, fetch, format ✓
│       ├── complaint/    ← classify, log, respond ✓
│       └── fallback/     ← classify, attempt, safety (TODO)
├── memory/
│   ├── store.py          ← conversation history (TODO)
│   └── vector_store.py   ← pgvector embeddings per client (TODO)
├── platforms/
│   ├── instagram.py      ← Instagram Graph API client ✓
│   ├── whatsapp.py       ← WhatsApp Cloud API client ✓
│   └── typing_simulator.py ← chunked send with typing indicator ✓
├── models/               ← SQLAlchemy models ✓
└── main.py               ← FastAPI webhook endpoints ✓
```

Files marked **TODO** have detailed comments explaining exactly what to implement — they are intentionally left empty for learning purposes.

## Setup

### 1. Prerequisites

- Python 3.11+
- Docker (for PostgreSQL + pgvector)

### 2. Clone and install

```bash
git clone <repo>
cd customermate
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Environment variables

```bash
cp .env.example .env
# Fill in your OpenAI API key and Meta app credentials
```

### 4. Start PostgreSQL + pgvector

```bash
docker compose up -d
```

### 5. Run migrations

```bash
alembic upgrade head
```

### 6. Start the server

```bash
uvicorn app.main:app --reload --port 8000
```

### 7. Expose via ngrok (for Meta webhooks)

```bash
ngrok http 8000
# Copy the HTTPS URL → set as webhook in Meta Developer Console
```

## Implementation order (TODO files)

Work through these in order — each one builds on the previous:

1. **`app/memory/store.py`** — conversation persistence (no LLM, pure SQL)
2. **`app/memory/vector_store.py`** — pgvector client wrapper (no LLM)
3. **`app/agents/state.py`** — read the comments, define the TypedDict
4. **`app/agents/subgraphs/rag/state.py`** and **`fallback/state.py`** — same
5. **`app/agents/subgraphs/rag/nodes.py`** — retrieve → validate → synthesize
6. **`app/agents/subgraphs/rag/graph.py`** — wire the RAG StateGraph
7. **`app/agents/subgraphs/fallback/nodes.py`** — classify → attempt → safety
8. **`app/agents/subgraphs/fallback/graph.py`** — wire the fallback StateGraph
9. **`app/agents/intention.py`** — two-level intent classification
10. **`app/agents/judge.py`** — LLM-as-judge + retry routing
11. **`app/agents/graph.py`** — main graph wiring all subgraphs

## Running tests

```bash
pytest tests/ -v
```

Tests that depend on TODO files are marked `@pytest.mark.skip` and will be re-enabled as you implement each file.

## Tech stack

| Layer | Technology |
|-------|-----------|
| API | FastAPI + uvicorn |
| Agents | LangGraph + LangChain |
| LLM | OpenAI GPT-4o |
| Embeddings | OpenAI text-embedding-3-small |
| Vector store | PostgreSQL + pgvector |
| Database ORM | SQLAlchemy (async) |
| Migrations | Alembic |
| Instagram API | Meta Graph API v19 |
| WhatsApp API | Meta Cloud API v19 |
| Escalation | Slack Incoming Webhooks |
| Deploy | Railway / Render |
