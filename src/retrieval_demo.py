"""Sanitized public sample of the Qyas retrieval approach.

Qyas is an on-premises, zero-egress RAG system for DGA compliance
documentation. The production system indexes DGA standards and
institutional records in Chroma and generates structured documents with
a local Qwen model via Ollama, behind a multi-tenant FastAPI platform.

This sample demonstrates the retrieval core with fully synthetic data
and zero dependencies, so it runs anywhere:

1. Chunking        -- standards/evidence split into retrievable chunks
                      with source metadata preserved for citation.
2. Tenant isolation-- every chunk carries a tenant id; retrieval for
                      one tenant can never return another tenant's
                      evidence (mirrors per-tenant schema isolation).
3. Ranked retrieval-- TF-IDF cosine ranking as a transparent stand-in
                      for vector search over embeddings.
4. Grounded answer -- the demo assembles an evidence-cited draft and
                      refuses to answer when retrieval finds nothing,
                      instead of letting the model improvise.
5. Arabic text     -- normalization folds hamza/alef variants, teh
                      marbuta, alef maksura, diacritics, and tatweel
                      so Arabic queries match documents written with
                      different orthographic conventions.

No institutional data, internal documents, credentials, or employer
code is included. Run it with:

    python -m src.retrieval_demo
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Synthetic corpus (illustrative only — not real DGA or institutional text)
# ---------------------------------------------------------------------------

SYNTHETIC_DOCUMENTS = [
    {
        "tenant": "tenant-a",
        "source": "synthetic-standard-1",
        "title": "Digital service availability requirement",
        "text": (
            "The organization shall monitor digital service availability "
            "and publish monthly uptime reports for critical services. "
            "Incidents affecting availability must be logged with impact "
            "and resolution time."
        ),
    },
    {
        "tenant": "tenant-a",
        "source": "synthetic-evidence-a1",
        "title": "Availability monitoring evidence",
        "text": (
            "Our monitoring dashboard tracks uptime for the portal and "
            "mobile app. Monthly availability reports are reviewed by "
            "the digital transformation committee."
        ),
    },
    {
        "tenant": "tenant-a",
        "source": "synthetic-standard-2",
        "title": "Data classification requirement",
        "text": (
            "All organizational data assets shall be classified by "
            "sensitivity, with handling rules for confidential data and "
            "periodic classification reviews."
        ),
    },
    {
        "tenant": "tenant-a",
        "source": "synthetic-standard-ar1",
        "title": "متطلب إتاحة الخدمات الرقمية",
        "text": (
            "تلتزم الجهة بمراقبة إتاحة الخدمات الرقمية ونشر تقارير "
            "شهرية عن نسبة التشغيل، مع توثيق الحوادث المؤثرة في "
            "الإتاحة وزمن معالجتها."
        ),
    },
    {
        "tenant": "tenant-b",
        "source": "synthetic-evidence-b1",
        "title": "Tenant B availability evidence",
        "text": (
            "Tenant B runs its own availability monitoring and uptime "
            "reporting for its internal services."
        ),
    },
]

# ---------------------------------------------------------------------------
# Chunking + tenant-scoped index
# ---------------------------------------------------------------------------


@dataclass
class Chunk:
    tenant: str
    source: str
    title: str
    text: str
    tokens: Counter = field(default_factory=Counter)


# Arabic orthographic variants that carry no retrieval meaning. Folding
# them lets a query typed with one convention ("الاتاحه") match a
# document written with another ("الإتاحة") — the common case in Saudi
# institutional corpora, where hamza and teh-marbuta usage is inconsistent.
_ARABIC_FOLD = str.maketrans(
    {
        "إ": "ا",
        "أ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ة": "ه",
        "ى": "ي",
        "ؤ": "و",
        "ئ": "ي",
        "ـ": "",  # tatweel (kashida)
    }
)
_DIACRITICS = re.compile(r"[ً-ٰٟ]")


def normalize_arabic(text: str) -> str:
    """Fold Arabic orthographic variants for retrieval matching."""
    return _DIACRITICS.sub("", text).translate(_ARABIC_FOLD)


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9؀-ۿ]+", normalize_arabic(text.lower()))


def chunk_document(doc: dict, max_words: int = 60) -> list[Chunk]:
    words = doc["text"].split()
    chunks = []
    for i in range(0, len(words), max_words):
        text = " ".join(words[i : i + max_words])
        chunks.append(
            Chunk(
                tenant=doc["tenant"],
                source=doc["source"],
                title=doc["title"],
                text=text,
                tokens=Counter(tokenize(text)),
            )
        )
    return chunks


class TenantIndex:
    """TF-IDF index where tenant isolation is enforced at query time."""

    def __init__(self, documents: list[dict]):
        self.chunks: list[Chunk] = []
        for doc in documents:
            self.chunks.extend(chunk_document(doc))
        doc_freq: Counter = Counter()
        for chunk in self.chunks:
            doc_freq.update(set(chunk.tokens))
        n = len(self.chunks)
        self.idf = {t: math.log((n + 1) / (df + 1)) + 1 for t, df in doc_freq.items()}

    def _vector(self, tokens: Counter) -> dict[str, float]:
        return {t: c * self.idf.get(t, 1.0) for t, c in tokens.items()}

    @staticmethod
    def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
        common = set(a) & set(b)
        if not common:
            return 0.0
        dot = sum(a[t] * b[t] for t in common)
        norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(
            sum(v * v for v in b.values())
        )
        return dot / norm if norm else 0.0

    def search(self, tenant: str, query: str, top_k: int = 3) -> list[tuple[Chunk, float]]:
        query_vec = self._vector(Counter(tokenize(query)))
        scored = [
            (chunk, self._cosine(query_vec, self._vector(chunk.tokens)))
            for chunk in self.chunks
            if chunk.tenant == tenant  # isolation: never cross tenants
        ]
        return sorted(
            (s for s in scored if s[1] > 0), key=lambda s: s[1], reverse=True
        )[:top_k]


# ---------------------------------------------------------------------------
# Grounded draft assembly (refuses without evidence)
# ---------------------------------------------------------------------------


def grounded_draft(index: TenantIndex, tenant: str, requirement: str) -> str:
    hits = index.search(tenant, requirement)
    if not hits:
        return (
            "INSUFFICIENT EVIDENCE: no indexed standard or record supports "
            "this requirement for this tenant. Escalate to the document "
            "owner instead of generating unsupported text."
        )
    lines = [f"Compliance draft for: {requirement}", ""]
    for chunk, score in hits:
        lines.append(f"- [{chunk.source}] {chunk.title} (score {score:.2f})")
        lines.append(f"  {chunk.text}")
    lines.append("")
    lines.append("Every statement above is traceable to a cited source chunk.")
    return "\n".join(lines)


def main() -> None:
    index = TenantIndex(SYNTHETIC_DOCUMENTS)
    print(grounded_draft(index, "tenant-a", "digital service availability uptime"))
    print()
    print(grounded_draft(index, "tenant-a", "quantum satellite telemetry"))
    print()
    # Tenant B's evidence must never leak into tenant A's results.
    leaked = [
        c.source
        for c, _ in index.search("tenant-a", "availability monitoring uptime")
        if c.tenant != "tenant-a"
    ]
    print(f"Cross-tenant leakage check: {'FAIL ' + str(leaked) if leaked else 'PASS'}")


if __name__ == "__main__":
    main()
