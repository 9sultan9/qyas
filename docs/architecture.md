# Qyas — Sanitized Architecture

> Sanitized public overview. No institutional data, internal documents,
> credentials, or employer code. Interface screenshots will be added
> once captured with synthetic data.

## Design constraints

1. **Zero egress** — institutional records and generated documents never
   leave the local network. Embedding, retrieval, and generation all
   run on-premises.
2. **Grounded output** — a compliance draft may only state what
   retrieved standard/evidence chunks support, with citations. When
   retrieval finds nothing, the system escalates instead of improvising.
3. **Tenant isolation** — each organization's evidence is isolated by
   design (per-tenant PostgreSQL schemas in production; tenant-scoped
   retrieval in the public sample), so one tenant can never retrieve
   another tenant's records.

## System view

```mermaid
flowchart TB
    subgraph OnPrem["On-premises network (zero egress)"]
        UI[Next.js interface] --> API[FastAPI services]
        API --> AUTH[Tenant context]
        AUTH --> RET[Retrieval]
        STD[DGA standards] --> IDX[Indexing pipeline]
        REC[Institutional records] --> IDX
        IDX --> VEC[(Chroma vector store)]
        VEC --> RET
        RET --> GEN[Local Qwen via Ollama]
        GEN --> DRAFT[Structured compliance draft with citations]
        API --> DB[(PostgreSQL per-tenant schemas)]
        RET --> EVAL[Retrieval evaluation]
    end
    DRAFT --> REVIEW[Human review before upload]
```

## Request flow

1. A user selects a DGA requirement inside their tenant workspace.
2. The API resolves tenant context; retrieval is scoped to that tenant
   plus the shared standards corpus.
3. Relevant standard clauses and institutional evidence chunks are
   retrieved with source metadata preserved.
4. The local Qwen model drafts structured documentation from the
   retrieved chunks only, citing sources per statement.
5. If retrieval returns no supporting evidence, the workflow returns
   an explicit insufficient-evidence state for the document owner.
6. A human reviews the draft before anything is uploaded externally.

## Why this shape

- Government compliance evidence is exactly the data that should not be
  sent to external AI APIs, so the model runs locally even at some
  cost in raw capability.
- Retrieval quality, not prompt cleverness, decides whether the draft
  is trustworthy — hence the dedicated
  [retrieval evaluation approach](retrieval-evaluation.md).
- Multi-tenancy is structural (schemas + scoped retrieval), not a
  filter added at the end.
