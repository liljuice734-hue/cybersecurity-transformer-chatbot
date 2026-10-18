import hashlib
import json
import fitz
import pytest
from src.ingest import load_manifest, extract_book
from src.prepare import prepare
from src.launch import needs_rebuild


def fixture_pdf(path):
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((30, 50), "Security fixture text with sufficient characters for ingestion.")
        doc.new_page()  # Intentionally blank: requires recorded review.
        doc.set_metadata({"title": "Original fixture", "author": "Test author"})
        doc.save(path)


def test_local_discovery_preserves_approval_status_and_metadata(tmp_path, monkeypatch):
    folder = tmp_path / "data/books"
    folder.mkdir(parents=True)
    fixture_pdf(folder / "test.pdf")
    monkeypatch.setattr("src.prepare.ROOT", tmp_path)
    cfg = {"mode": "development", "manifest": str(tmp_path / "data/local.json")}
    books = prepare(cfg)
    assert len(books) == 1
    assert books[0]["approved"] is False
    assert books[0]["title"] == "Original fixture"
    assert books[0]["author"] == "Test author"
    assert "verify" in books[0]["edition"]
    books[0]["edition"] = "Verified test edition"
    (tmp_path / "data/local.json").write_text(json.dumps(books))
    assert prepare(cfg)[0]["edition"] == "Verified test edition"
    assert load_manifest(cfg["manifest"], 1, require_approval=False)
    with pytest.raises(ValueError, match="approval"):
        load_manifest(cfg["manifest"], 1)


def test_submission_does_not_allow_automatic_discovery():
    with pytest.raises(ValueError, match="local testing"):
        prepare({"mode": "submission"})


def test_no_pdfs_has_actionable_error(tmp_path, monkeypatch):
    monkeypatch.setattr("src.prepare.ROOT", tmp_path)
    with pytest.raises(ValueError, match="No PDF"):
        prepare({"mode": "development", "manifest": str(tmp_path / "local.json")})


def test_sparse_page_review_is_bound_to_pdf_hash(tmp_path):
    pdf = tmp_path / "fixture.pdf"
    fixture_pdf(pdf)
    book = {"book_id": "FIXTURE", "title": "Fixture", "author": "Test", "edition": "1",
            "resolved_path": str(pdf), "reviewed_low_text_pages": [2]}
    _, report = extract_book(book, "TEST", "cybersecurity")
    assert report["issues"][0]["reviewed"] is False
    book["reviewed_pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
    _, report = extract_book(book, "TEST", "cybersecurity")
    assert report["issues"][0]["reviewed"] is True
    book["reviewed_pdf_sha256"] = "incorrect hash"
    _, report = extract_book(book, "TEST", "cybersecurity")
    assert report["issues"][0]["reviewed"] is False


def test_launcher_rebuilds_missing_index(tmp_path):
    assert needs_rebuild({"index_dir": str(tmp_path / "index")}, []) is True
