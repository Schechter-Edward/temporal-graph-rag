from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List

from temporal_graph_rag.types import FusedRetrievalResult
from .algebra import Interval, relate


@dataclass
class ContradictionFlag:
    doc_id_a: str
    doc_id_b: str
    relation: str
    reason: str


@dataclass
class ConsistencyResult:
    contradictions: List[ContradictionFlag] = field(default_factory=list)

    @property
    def has_contradictions(self) -> bool:
        return bool(self.contradictions)

    def as_warnings(self) -> List[str]:
        return [f.reason for f in self.contradictions]


def check_consistency(results: List[FusedRetrievalResult]) -> ConsistencyResult:
    """Detect temporal contradictions among retrieved results.

    Two results are flagged when their valid-time windows overlap (per Allen's
    interval algebra) and they share named entities, suggesting contradictory
    claims about the same real-world entity over the same time period.
    """
    flags: List[ContradictionFlag] = []
    dated = [r for r in results if r.valid_from is not None]

    for i, a in enumerate(dated):
        for b in dated[i + 1:]:
            a_end = a.valid_to or datetime.max
            b_end = b.valid_to or datetime.max
            try:
                iv_a = Interval(a.valid_from, a_end)
                iv_b = Interval(b.valid_from, b_end)
            except ValueError:
                continue

            rel = relate(iv_a, iv_b)
            if rel in ("overlaps", "during", "starts", "finishes", "equals"):
                shared = _entities(a.content) & _entities(b.content)
                if shared:
                    flags.append(
                        ContradictionFlag(
                            doc_id_a=a.doc_id,
                            doc_id_b=b.doc_id,
                            relation=rel,
                            reason=(
                                f"Possible contradiction: docs {a.doc_id!r} and "
                                f"{b.doc_id!r} overlap ({rel}) on entities: "
                                f"{', '.join(sorted(shared))}"
                            ),
                        )
                    )

    return ConsistencyResult(contradictions=flags)


def _entities(text: str) -> set[str]:
    """Extract capitalised words as candidate named entities."""
    return {
        word.rstrip(".,;:!?")
        for word in text.split()
        if word[:1].isupper() and len(word) > 1
    }
