import fitz
from src.library import sync_library, distinct_books
from src.offline import OfflineRetriever


def write_pdf(path, title, text):
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((30, 60), text)
        doc.set_metadata({"title": title, "author": "Fixture author"})
        doc.save(path)


def test_folder_sync_add_change_delete_and_no_recompile(tmp_path, monkeypatch):
    folder = tmp_path / "data/books"
    folder.mkdir(parents=True)
    monkeypatch.setattr("src.prepare.ROOT", tmp_path)
    monkeypatch.setattr("src.library.ROOT", tmp_path)
    cfg = {"mode": "development", "manifest": str(tmp_path / "data/local.json"), "minimum_books": 1,
           "index_dir": str(tmp_path / "data/processed/index"), "group_id": "TEST", "subject": "cybersecurity",
           "retrieval": {"top_k": 5, "max_question_chars": 1000, "min_score": 0.35}}
    write_pdf(folder / "one.pdf", "Fixture one", "Authentication verifies identity before a user is allowed to access the system.")
    assert sync_library(cfg)
    assert not sync_library(cfg)
    import src.offline as offline
    original_extract = offline.extract_book
    extracted = []
    def counted_extract(book, *args):
        extracted.append(book["source_file"] if "source_file" in book else book["path"])
        return original_extract(book, *args)
    monkeypatch.setattr(offline, "extract_book", counted_extract)
    write_pdf(folder / "two.pdf", "Fixture two", "Authorisation decides which permissions and resources each user is allowed to access.")
    assert sync_library(cfg)
    r = OfflineRetriever(cfg)
    assert len(r.metadata["books"]) == 2
    assert r.retrieve("authorization")[0]["title"] == "Fixture two"
    assert extracted == ["two.pdf"]  # Existing PDF was not extracted again.
    extracted.clear()
    write_pdf(folder / "one.pdf", "Fixture one", "Backups support reliable recovery after information loss or a ransomware incident.")
    assert sync_library(cfg)
    assert extracted == ["one.pdf"]
    assert OfflineRetriever(cfg).retrieve("backups")[0]["title"] == "Fixture one"
    (folder / "one.pdf").unlink()
    assert sync_library(cfg)
    assert len(OfflineRetriever(cfg).metadata["books"]) == 1
    assert not sync_library(dict(cfg, mode="submission"))


def test_chapters_count_as_one_book():
    reports = [{"book_id": "CH1", "work_id": "ONE_BOOK"}, {"book_id": "CH2", "work_id": "ONE_BOOK"}, {"book_id": "OTHER"}]
    assert distinct_books(reports) == 2
