import pytest
from src.citations import verify_explanation, valid_response


@pytest.fixture
def notes():
    values = [
        {"label": "S1", "book_id": "A", "page": 3, "chunk_id": "A_P3", "text": "Authentication verifies the identity of a user before access is granted."},
        {"label": "S2", "book_id": "B", "page": 9, "chunk_id": "B_P9", "text": "Authorization determines which resources an authenticated user is allowed to access."}]
    return values, {p["chunk_id"]: dict(p) for p in values}


def test_clear_paraphrases_with_application_numbered_sources(notes):
    supplied, stored = notes
    response = verify_explanation("Authentication checks who you are. [S1]\n\nAuthorization decides what you may access. [S2]", supplied, stored)
    assert not response["insufficient_evidence"]
    assert "Authentication checks who you are. [1]" in response["answer"]
    assert "Authorization decides what you may access. [2]" in response["answer"]
    assert len(response["sources"]) == 2
    assert valid_response(response, stored)


def test_one_combined_point_can_cite_two_books(notes):
    supplied, stored = notes
    response = verify_explanation("Checking identity and deciding access are separate steps. [S1][S2]", supplied, stored)
    assert not response["insufficient_evidence"]
    assert response["answer"].endswith("[1] [2]")


@pytest.mark.parametrize("draft", [
    "A claim without any source.", "A claim from a made-up source. [S99]",
    "Authentication identifies the user. [S1] Another uncited claim.",
    "Security improves by 99 percent. [S1]", "A claim from an invalid source. [Sx]",
    "INSUFFICIENT_EVIDENCE"])
def test_unsupported_or_uncited_explanations_refuse(notes, draft):
    supplied, stored = notes
    assert verify_explanation(draft, supplied, stored)["insufficient_evidence"]


def test_supplied_evidence_must_match_stored_text_and_page(notes):
    supplied, stored = notes
    changed = [dict(supplied[0], page=99)]
    assert verify_explanation("Identity is checked first. [S1]", changed, stored)["insufficient_evidence"]
    changed = [dict(supplied[0], text="A fabricated source passage claiming something entirely different.")]
    assert verify_explanation("Identity is checked first. [S1]", changed, stored)["insufficient_evidence"]
