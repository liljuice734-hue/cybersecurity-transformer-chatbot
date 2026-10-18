from src.attribution import attribute_explanation
from src.citations import valid_response


def evidence():
    notes = [
        {"label": "S1", "book_id": "A", "page": 3, "chunk_id": "A_P3", "text": "Authentication verifies the identity of a user before access is granted."},
        {"label": "S2", "book_id": "B", "page": 9, "chunk_id": "B_P9", "text": "Authorization determines which resources an authenticated user is allowed to access."}]
    return notes, {p["chunk_id"]: dict(p) for p in notes}


def test_omitted_tags_can_be_grounded_in_two_actual_notes():
    notes, stored = evidence()
    draft = "Authentication verifies identity, while authorization determines access permissions for resources."
    response = attribute_explanation(draft, notes, stored)
    assert not response["insufficient_evidence"]
    assert {source["book_id"] for source in response["sources"]} == {"A", "B"}
    assert valid_response(response, stored)


def test_invented_explicit_tags_are_not_repaired():
    notes, stored = evidence()
    response = attribute_explanation("Authentication verifies identity. [S99]", notes, stored)
    assert response["insufficient_evidence"]


def test_weak_or_unrelated_explanation_is_not_automatically_cited():
    notes, stored = evidence()
    response = attribute_explanation("Authentication involves astronomical photons and unexplained chemical reactions.", notes, stored)
    assert response["insufficient_evidence"]
