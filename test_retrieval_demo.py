"""Tests for the sanitized Qyas retrieval sample."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.retrieval_demo import SYNTHETIC_DOCUMENTS, TenantIndex, grounded_draft


def make_index() -> TenantIndex:
    return TenantIndex(SYNTHETIC_DOCUMENTS)


def test_retrieves_relevant_standard_and_evidence():
    hits = make_index().search("tenant-a", "digital service availability uptime")
    sources = [chunk.source for chunk, _ in hits]
    assert "synthetic-standard-1" in sources
    assert "synthetic-evidence-a1" in sources


def test_tenant_isolation_never_leaks():
    hits = make_index().search("tenant-a", "availability monitoring uptime reporting")
    assert hits
    assert all(chunk.tenant == "tenant-a" for chunk, _ in hits)


def test_insufficient_evidence_refuses_to_improvise():
    draft = grounded_draft(make_index(), "tenant-a", "quantum satellite telemetry")
    assert draft.startswith("INSUFFICIENT EVIDENCE")


def test_draft_cites_sources():
    draft = grounded_draft(make_index(), "tenant-a", "data classification confidential")
    assert "[synthetic-standard-2]" in draft
