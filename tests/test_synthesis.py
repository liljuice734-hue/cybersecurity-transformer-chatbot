import copy
import json
import pytest
from src.citations import verify_synthesis, valid_response
from src.synthesis import choose_evidence, focus_excerpt


@pytest.fixture
def evidence():
    notes = [
        {"label": "S1", "book_id": "A", "work_id": "WORK_A", "page": 3, "chunk_id": "A_P3_C01", "text": "Authentication verifies the identity of a user before access is granted."},
        {"label": "S2", "book_id": "B", "work_id": "WORK_B", "page": 9, "chunk_id": "B_P9_C01", "text": "Authorization determines which resources an authenticated user is allowed to access."}]
    return notes, {p["chunk_id"]: dict(p) for p in notes}


def draft():
    return {"claims": [
        {"text": "Authentication checks who you are.", "citations": [{"id": "S1", "quote": "Authentication verifies the identity of a user"}]},
        {"text": "Authorization decides what you may access after your identity is checked.", "citations": [{"id": "S2", "quote": "Authorization determines which resources an authenticated user is allowed to access."}]}]}


def test_paraphrasing_and_multiple_book_citations(evidence):
    notes, stored = evidence
    result = verify_synthesis(json.dumps(draft()), notes, stored)
    assert not result["insufficient_evidence"]
    assert "Authentication checks who you are. [1]" in result["answer"]
    assert "[2]" in result["answer"]
    assert {s["book_id"] for s in result["sources"]} == {"A", "B"}
    assert valid_response(result, stored)
    assert result["answer"] not in notes[0]["text"]


@pytest.mark.parametrize("kind", ["invented_source", "invented_quote", "missing_citation", "invented_number", "model_marker"])
def test_untraceable_synthesis_rejected(evidence, kind):
    notes, stored = evidence
    value = draft()
    if kind == "invented_source":
        value["claims"][0]["citations"][0]["id"] = "S99"
    elif kind == "invented_quote":
        value["claims"][0]["citations"][0]["quote"] = "A completely invented quotation that is not in either source."
    elif kind == "missing_citation":
        value["claims"][0]["citations"] = []
    elif kind == "invented_number":
        value["claims"][0]["text"] = "Authentication reduces risk by 99%."
    else:
        value["claims"][0]["text"] += " [S99]"
    assert verify_synthesis(value, notes, stored)["insufficient_evidence"]


def test_evidence_must_be_supplied_and_match_stored_page(evidence):
    notes, stored = evidence
    assert verify_synthesis(draft(), notes[:1], stored)["insufficient_evidence"]
    changed = copy.deepcopy(notes)
    changed[0]["page"] = 300
    assert verify_synthesis(draft(), changed, stored)["insufficient_evidence"]


def test_malformed_or_empty_draft_refuses(evidence):
    notes, stored = evidence
    for value in ("not JSON", '{"claims":[]}', {"claims": "invalid"}):
        assert verify_synthesis(value, notes, stored)["insufficient_evidence"]


def test_book_diversity_treats_chapters_as_one_work(evidence):
    notes, _ = evidence
    first = notes[0]
    another_chapter = dict(first, book_id="CHAPTER_2", chunk_id="CHAPTER_2_P1", work_id="WORK_A")
    selected = choose_evidence("question", [first, another_chapter, notes[1]], 2)
    assert [p["work_id"] for p in selected] == ["WORK_A", "WORK_B"]


def test_excerpt_is_contiguous_original_text():
    text = "Introduction to the chapter. Authentication checks user identity. Authorization controls access to resources."
    excerpt = focus_excerpt("What is authorization?", text, max_words=8)
    assert excerpt in text
    assert "Authorization" in excerpt


def test_substantive_explanation_preferred_to_objectives(evidence):
    notes, _ = evidence
    objectives = dict(notes[0], chunk_id="OBJECTIVES", text="Learning Objectives: distinguish authentication from authorization and describe security policies.")
    chosen = choose_evidence("What is authentication?", [objectives, notes[0]], 1)
    assert chosen[0]["chunk_id"] == notes[0]["chunk_id"]
