from datetime import datetime

from temporal_graph_rag.types import FusedRetrievalResult
from temporal_graph_rag.temporal.consistency import check_consistency


def dt(y, m, d):
    return datetime(y, m, d)


def make_result(doc_id, content, valid_from, valid_to=None):
    return FusedRetrievalResult(
        doc_id=doc_id,
        content=content,
        sources=["graph"],
        fused_score=0.5,
        source_scores={"graph": 0.5},
        valid_from=valid_from,
        valid_to=valid_to,
    )


def test_no_contradictions_non_overlapping():
    """Sequential validity windows produce no flags."""
    results = [
        make_result("a", "Alice led Project Orion.", dt(2023, 1, 1), dt(2023, 12, 31)),
        make_result("b", "Bob led Project Orion.", dt(2024, 1, 1), dt(2024, 12, 31)),
    ]
    cr = check_consistency(results)
    assert not cr.has_contradictions


def test_overlapping_shared_entities_flagged():
    """Two docs with overlapping windows and a shared named entity are flagged."""
    results = [
        make_result("a", "Alice led Project Orion.", dt(2023, 1, 1), dt(2024, 6, 30)),
        make_result("b", "Alice joined the Orion team.", dt(2023, 6, 1), dt(2024, 1, 1)),
    ]
    cr = check_consistency(results)
    assert cr.has_contradictions
    assert any("Alice" in w for w in cr.as_warnings())


def test_undated_results_skipped():
    """Results without valid_from are ignored by the consistency checker."""
    results = [
        make_result("a", "Alice led Project Orion.", None),
        make_result("b", "Alice left the team.", None),
    ]
    cr = check_consistency(results)
    assert not cr.has_contradictions


def test_single_result_no_contradictions():
    """A single result can never contradict itself."""
    results = [
        make_result("a", "Alice led Project Orion.", dt(2023, 1, 1), dt(2024, 1, 1)),
    ]
    cr = check_consistency(results)
    assert not cr.has_contradictions


def test_warnings_list_matches_contradictions():
    """as_warnings() length equals contradictions count."""
    results = [
        make_result("a", "Alice led Project Orion.", dt(2023, 1, 1), dt(2024, 6, 30)),
        make_result("b", "Alice joined the Orion team.", dt(2023, 6, 1), dt(2024, 1, 1)),
    ]
    cr = check_consistency(results)
    assert len(cr.as_warnings()) == len(cr.contradictions)
