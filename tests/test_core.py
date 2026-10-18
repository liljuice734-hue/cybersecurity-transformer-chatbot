import copy
import json
import re
import pytest
from src.chunk import clean_text, chunk_page
from src.citations import verify_quote, refusal, valid_response
from src.ingest import load_manifest
from src.generate import Assistant
from src.evaluate import recall_at_k, summarize_human


class Tokenizer:
    def __call__(self, text, **kwargs):
        return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}


@pytest.fixture
def passage():
    return {"group_id": "TEST", "subject": "cybersecurity", "book_id": "B1", "title": "Fixture",
            "author": "Test", "edition": "1", "page": 7, "chunk_id": "B1_P7_C01",
            "text": "Least privilege limits permissions to those needed for a task."}


def test_chunk_overlap_and_metadata(passage):
    passage["text"] = "zero one two three four five six seven eight"
    chunks = chunk_page(passage, Tokenizer(), 4, 1)
    assert [c["text"] for c in chunks] == ["zero one two three", "three four five six", "six seven eight"]
    assert all(all(c[k] == passage[k] for k in ("group_id", "subject", "book_id", "title", "author", "edition", "page")) for c in chunks)
    assert len({c["chunk_id"] for c in chunks}) == 3


@pytest.mark.parametrize("size,overlap", [(0, 0), (2, 2), (2, -1)])
def test_invalid_chunks(passage, size, overlap):
    with pytest.raises(ValueError):
        chunk_page(passage, Tokenizer(), size, overlap)


def test_empty_and_cleaning(passage):
    assert clean_text(" a\n b\x00 ") == "a b"
    passage["text"] = "  "
    assert chunk_page(passage, Tokenizer()) == []


def test_verified_span(passage):
    store = {passage["chunk_id"]: passage}
    result = verify_quote("Least privilege limits permissions", [passage], store)
    assert not result["insufficient_evidence"]
    assert valid_response(result, store)
    assert result["sources"][0]["page"] == 7


@pytest.mark.parametrize("answer", ["An invented security claim with a fake source.", "INSUFFICIENT EVIDENCE", "yes"])
def test_hallucinations_rejected(passage, answer):
    assert verify_quote(answer, [passage], {passage["chunk_id"]: passage}) == refusal()


def test_tampered_page_rejected(passage):
    changed = dict(passage, page=100)
    assert verify_quote(passage["text"], [changed], {passage["chunk_id"]: passage}) == refusal()


def test_not_supplied_cannot_be_cited(passage):
    assert verify_quote(passage["text"], [], {passage["chunk_id"]: passage}) == refusal()


def test_bad_response_rejected(passage):
    assert valid_response(refusal(), {})
    assert not valid_response({"answer": "hi", "sources": [], "insufficient_evidence": False}, {})
    r = verify_quote(passage["text"], [passage], {passage["chunk_id"]: passage})
    r["sources"][0]["page"] = 99
    assert not valid_response(r, {passage["chunk_id"]: passage})


def test_manifest_requires_real_metadata(tmp_path):
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps([{"book_id": "B1"}]))
    with pytest.raises(ValueError):
        load_manifest(p, 1)
    p.write_text("[]")
    with pytest.raises(ValueError):
        load_manifest(p)


def test_refusal_does_not_load_generator(passage):
    class FakeRetriever:
        passages = [passage]
        cfg = {"retrieval": {"top_k": 5, "min_score": 0.5}}
        def retrieve(self, q, k):
            return [dict(passage, score=0.1)]
    assistant = Assistant(FakeRetriever())
    result, _ = assistant.ask("unsupported question")
    assert result == refusal()
    assert assistant.generator is None


def test_recall_counts_gold_pages_not_duplicate_chunks():
    expected = [{"book_id": "B", "page": 1}, {"book_id": "B", "page": 2}]
    assert recall_at_k(expected, [expected[0], expected[0]]) == 0.5
    assert recall_at_k([], []) is None


def test_human_ratings_never_copied_from_gold():
    report = {"metrics": {}, "results": [{"human_correct": True}, {"human_correct": None}]}
    result = summarize_human(report)
    assert result["metrics"]["human_answer_correctness"] == 1
    assert result["metrics"]["human_review_coverage"] == 0.5
