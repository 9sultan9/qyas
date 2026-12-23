# Qyas — On-Premises RAG for DGA Compliance

Qyas is a zero-egress, on-premises RAG system that helps a Saudi government organization turn Digital Government Authority (DGA) standards and its own institutional records into structured, ready-to-upload compliance documentation — without data leaving the local network.

> Public showcase only. This repository contains no institutional data, internal documents, credentials, or employer code.

## Problem

Digital maturity and compliance evidence is scattered across standards, internal records, and departmental knowledge. Preparing structured compliance documentation manually is slow, inconsistent, and sensitive because the source material should not be sent to external AI services.

## Solution

1. Index DGA standard requirements and institutional records locally in Chroma.
2. Retrieve the relevant standard and evidence for a given requirement.
3. Generate structured compliance documentation with a local Qwen model running through Ollama.
4. Serve the workflow through a multi-tenant platform with per-tenant PostgreSQL schema isolation.

## Architecture

```mermaid
flowchart LR
    A[DGA standard requirement] --> R[Retrieval]
    B[Institutional records] --> V[(Chroma vector store)]
    V --> R
    R --> G[Local Qwen via Ollama]
    G --> O[Structured compliance document]
    UI[Next.js interface] --> API[FastAPI services]
    API --> R
    API --> DB[(PostgreSQL per-tenant schemas)]
```

Everything in the generation path runs on-premises. No institutional data leaves the network.

## Public sample in this repository

A sanitized, runnable sample of the retrieval core — fully synthetic data, no institutional records or employer code:

- [`docs/architecture.md`](docs/architecture.md) — system view, design constraints (zero egress, grounded output, tenant isolation), and request flow.
- [`docs/retrieval-evaluation.md`](docs/retrieval-evaluation.md) — how retrieval quality, grounding, refusal, and tenant isolation are measured.
- [`src/retrieval_demo.py`](src/retrieval_demo.py) — chunking, tenant-scoped TF-IDF retrieval, citation-grounded drafts, and insufficient-evidence refusal, with zero dependencies.
- [`tests/test_retrieval_demo.py`](tests/test_retrieval_demo.py) — tests asserting ranking, zero cross-tenant leakage, and refusal behaviour.
- [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — CI runs the tests and demo on every push.

Run it yourself:

```bash
python -m src.retrieval_demo
```

In production, TF-IDF stands in for Chroma vector search over embeddings and the draft assembly is performed by a local Qwen model via Ollama, behind the same tenant-scoped, citation-first contract.

## My role

Idea owner, interface designer, and sole engineer. I proposed the concept to department management during cooperative training at NCVC, indexed the DGA standards, designed the interface, and built the prototype end to end.

## Stack

FastAPI · Next.js · PostgreSQL · Chroma · Ollama · Qwen · Docker · AWS

## Engineering focus

- Air-gapped / on-premises LLM deployment for privacy-sensitive government workflows.
- Retrieval quality over standards and institutional evidence, not generic chatbot answers.
- Multi-tenant data isolation by design.
- Auditability: generated output is grounded in retrieved standards and records.

---

Built by [Sultan Al-Dawsari](https://github.com/9sultan9), AI Forward Deployed Engineer.
