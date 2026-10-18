import pytest
from src.attribution import attach_checked_sources


def notes():
    rows = [
        {"label": "S1", "book_id": "A", "page": 3, "chunk_id": "A_P3", "text": "Least privilege limits access to the permissions needed for a role."},
        {"label": "S2", "book_id": "B", "page": 9, "chunk_id": "B_P9", "text": "Multi-factor authentication combines evidence from different factor categories."}]
    return rows, {n["chunk_id"]: dict(n) for n in rows}


def test_separate_source_selection_uses_only_supplied_stored_notes():
    supplied, stored = notes()
    result = attach_checked_sources("Least privilege limits permissions. Multi-factor authentication checks identity using different factors.", "S1,S2", supplied, stored)
    assert not result["insufficient_evidence"]
    assert {s["book_id"] for s in result["sources"]} == {"A", "B"}


@pytest.mark.parametrize("choice", ["NONE", "S99", "S1 and an invented textbook", "", "S1,S8"])
def test_invalid_source_selection_is_rejected(choice):
    supplied, stored = notes()
    assert attach_checked_sources("Least privilege limits permissions.", choice, supplied, stored)["insufficient_evidence"]


def test_source_selection_does_not_bypass_numeric_provenance():
    supplied, stored = notes()
    assert attach_checked_sources("Least privilege reduces attacks by 99 percent.", "S1", supplied, stored)["insufficient_evidence"]
