import json
import pytest
import numpy as np
import fitz
from src.ingest import extract_book
from src.config import load_settings
from src.index import build
from src.retrieve import Retriever


def make_book(tmp_path, text=True):
    path = tmp_path / "fixture.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        if text:
            page.insert_text((40, 60), "Least privilege limits the permissions assigned to each user account.")
        doc.save(path)
    return {"book_id": "TEST", "title": "Fixture", "author": "Test", "edition": "1",
            "path": str(path), "resolved_path": str(path), "approved": True,
            "permission_basis": "Original automated test fixture"}


def test_pdf_page_metadata(tmp_path):
    pages, report = extract_book(make_book(tmp_path), "G", "cybersecurity")
    assert pages[0]["page"] == 1
    assert pages[0]["title"] == "Fixture"
    assert report["issues"] == []
    assert len(report["sha256"]) == 64


def test_blank_pdf_requires_ocr(tmp_path):
    with pytest.raises(ValueError, match="OCR"):
        extract_book(make_book(tmp_path, False), "G", "cybersecurity")


def test_missing_pdf(tmp_path):
    book = make_book(tmp_path)
    book["resolved_path"] = str(tmp_path / "absent.pdf")
    with pytest.raises(FileNotFoundError):
        extract_book(book, "G", "cybersecurity")


def test_corrupt_pdf(tmp_path):
    book = make_book(tmp_path)
    (tmp_path / "fixture.pdf").write_bytes(b"not a pdf")
    with pytest.raises(Exception):
        extract_book(book, "G", "cybersecurity")


def test_real_faiss_roundtrip_without_model_download(tmp_path, monkeypatch):
    # Test FAISS and persistence with a deterministic injected encoder, not an AI accuracy result.
    from tests.test_core import Tokenizer
    class FakeEmbedder:
        tokenizer = Tokenizer()
        max_tokens = 256
        def __init__(self, settings):
            pass
        def encode(self, texts):
            return np.array([[1., 0., 0.] for _ in texts], dtype="float32")
    monkeypatch.setattr("src.index.Embedder", FakeEmbedder)
    book = make_book(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps([book]))
    cfg = load_settings()
    cfg.update(manifest=str(manifest), index_dir=str(tmp_path / "index"), minimum_books=1)
    assert build(cfg)["books"] == 1
    retriever = Retriever(cfg, FakeEmbedder({}))
    assert retriever.retrieve("privilege", 5)[0]["book_id"] == "TEST"
    with pytest.raises(ValueError):
        retriever.retrieve("", 5)
    with pytest.raises(ValueError):
        retriever.retrieve("test", 0)
    bad = dict(cfg, group_id="different")
    with pytest.raises(ValueError, match="rebuild"):
        Retriever(bad, FakeEmbedder({}))
    pointer = tmp_path / "index" / "CURRENT"
    generation = pointer.read_text()
    (tmp_path / "index" / generation / "passages.json").write_text("[]")
    with pytest.raises(ValueError, match="Corrupt"):
        Retriever(cfg, FakeEmbedder({}))
