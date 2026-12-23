"""Tests for the sanitized Qyas retrieval sample."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.retrieval_demo import (
    SYNTHETIC_DOCUMENTS,
    TenantIndex,
    grounded_draft,
    normalize_arabic,
    tokenize,
)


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


def test_normalize_arabic_folds_variants():
    assert normalize_arabic("الإتاحة") == normalize_arabic("الاتاحه")
    assert normalize_arabic("مؤسسة") == normalize_arabic("موسسه")
    assert normalize_arabic("الخِدْمَة") == normalize_arabic("الخدمه")
    assert normalize_arabic("الخدمـــة") == normalize_arabic("الخدمة")


def test_arabic_query_matches_different_orthography():
    # Query typed without hamza / with heh must still retrieve the
    # document written with hamza / teh marbuta.
    hits = make_index().search("tenant-a", "اتاحه الخدمات الرقميه")
    sources = [chunk.source for chunk, _ in hits]
    assert "synthetic-standard-ar1" in sources


def test_tokenize_keeps_arabic_and_latin():
    tokens = tokenize("خدمة API الرقمية")
    assert "api" in tokens
    assert normalize_arabic("خدمة") in tokens
