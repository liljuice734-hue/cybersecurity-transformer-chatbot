import json
import fitz
import pytest
from src.offline import build_offline, OfflineRetriever, OfflineAssistant, keywords
from src.citations import valid_response


@pytest.fixture
def library(tmp_path):
    path = tmp_path / "original.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((30, 50), "Least privilege means giving users only the permissions required for their tasks.")
        doc.save(path)
    manifest = tmp_path / "manifest.json"
    books = [{"book_id": "TEST", "title": "Original fixture", "author": "Test", "edition": "1",
              "path": str(path), "approved": False, "permission_basis": "Original test text"}]
    manifest.write_text(json.dumps(books))
    cfg = {"mode": "development", "manifest": str(manifest), "minimum_books": 1,
           "index_dir": str(tmp_path / "transformer-index"), "group_id": "TEST", "subject": "cybersecurity",
           "retrieval": {"top_k": 5, "max_question_chars": 1000, "min_score": 0.35}}
    build_offline(cfg, books)
    return cfg, books


def test_offline_real_pdf_retrieval_and_citation(library):
    cfg, books = library
    assistant = OfflineAssistant(OfflineRetriever(cfg))
    result, passages = assistant.ask("What is least privilege?")
    assert not result["insufficient_evidence"]
    assert result["sources"] == [{"book_id": "TEST", "page": 1, "chunk_id": "TEST_P1_K01"}]
    assert valid_response(result, assistant.stored)
    assert passages[0]["score_kind"] == "keyword coverage"
    assert assistant.generator is None
    build_offline(cfg, books)  # Reuse unchanged index.


def test_offline_unanswerable_and_fts_punctuation(library):
    cfg, _ = library
    assistant = OfflineAssistant(OfflineRetriever(cfg))
    assert assistant.ask("What is the boiling point of nitrogen?")[0]["insufficient_evidence"]
    result, _ = assistant.ask('"least" OR privilege; DROP TABLE passages;')
    assert valid_response(result, assistant.stored)
    assert assistant.retriever.retrieve("least privilege")


def test_offline_rejects_invalid_questions(library):
    cfg, _ = library
    r = OfflineRetriever(cfg)
    with pytest.raises(ValueError):
        r.retrieve("")
    with pytest.raises(ValueError):
        r.retrieve("privilege", 0)
    assert r.retrieve("what is it?") == []


def test_offline_does_not_bypass_submission_approval(library):
    cfg, books = library
    cfg["mode"] = "submission"
    cfg["group_id"] = "OTHER"
    with pytest.raises(ValueError, match="approval"):
        build_offline(cfg, books)


@pytest.mark.parametrize("change", [{"group_id": "DIFFERENT"}, {"mode": "submission"}])
def test_cached_library_cannot_be_used_under_wrong_configuration(library, change):
    cfg, _ = library
    changed = dict(cfg, **change)
    with pytest.raises(ValueError):
        OfflineRetriever(changed)
