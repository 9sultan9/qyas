# Qyas — Retrieval Evaluation Approach

> Sanitized public overview using synthetic examples only. No real
> standards text, institutional records, or evaluation data is included.

In a compliance RAG system, a fluent draft built on the wrong evidence
is worse than no draft. Qyas therefore evaluates retrieval separately
from generation, before any model output is trusted.

## What is measured

| Layer | Question it answers | Example metric |
|---|---|---|
| Retrieval | Did we fetch the right standard clause and evidence? | Recall@k, MRR over labelled requirement→source pairs |
| Grounding | Does every draft statement trace to a retrieved chunk? | Citation coverage; unsupported-statement rate |
| Refusal | Does the system escalate when evidence is missing? | Insufficient-evidence precision/recall |
| Isolation | Can tenant A ever retrieve tenant B evidence? | Cross-tenant leakage tests (must be zero) |
| Regression | Did a chunking/embedding/model change break quality? | Same suite rerun in CI before release |

## Test case shape (synthetic example)

```json
{
  "requirement": "digital service availability uptime reporting",
  "tenant": "tenant-a",
  "expected_sources": ["synthetic-standard-1", "synthetic-evidence-a1"],
  "must_not_return_tenants": ["tenant-b"],
  "expect_insufficient_evidence": false
}
```

Negative cases matter as much as positive ones: a requirement with no
indexed evidence must produce the insufficient-evidence state, not a
plausible-sounding draft.

## Failure modes watched

- **Near-miss standards** — retrieving a similar clause from the wrong
  standard family; caught by expected-source labels.
- **Evidence drift** — institutional records updated but the index
  stale; caught by re-indexing checks and freshness timestamps.
- **Chunk boundary loss** — a requirement split across chunks so no
  single chunk matches; caught by recall drops after chunking changes.
- **Tenant leakage** — any cross-tenant hit fails the suite outright,
  regardless of other scores.
- **Confident gap-filling** — generation adding statements with no
  cited chunk; caught by citation-coverage checks.

## In this repository

[`src/retrieval_demo.py`](../src/retrieval_demo.py) implements the
tenant-scoped retrieval and refusal behaviour over a synthetic corpus,
and [`tests/test_retrieval_demo.py`](../tests/test_retrieval_demo.py)
asserts ranking, isolation, and insufficient-evidence handling. CI
runs both on every push.
